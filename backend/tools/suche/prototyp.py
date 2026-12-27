"""Prototyp Chunks und Suche (M2, Schritt 1 aus ki/plaene/PLAN-M2-Chunking-Suche.md).

DoclingDocument -> Rauschen entfernen -> HybridChunker -> BGE-M3 (lokal) -> Vektor-, FTS5- und hybride Suche.
Vergleicht mehrere Varianten auf einem Fragenkatalog und baut eine HTML-Ansicht.
Private Daten bleiben außerhalb des Projekts: Dokument, Fragen und Ausgabe werden als Pfade übergeben.

Aufruf (vom Projektordner):
  PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.suche.prototyp \
      --dokument <dokument.json> --fragen <fragen.json> --bilder <ordner mit Seitenbildern> --aus <ausgabeordner>
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sqlite3
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from docling_core.transforms.chunker.hierarchical_chunker import (
    ChunkingDocSerializer,
    ChunkingSerializerProvider,
)
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from docling_core.transforms.serializer.markdown import MarkdownParams, MarkdownTableSerializer
from docling_core.types.doc import ContentLayer, DocItemLabel, DoclingDocument

MODELL = "BAAI/bge-m3"
RRF_K = 60

# Zeilen, die Docling nicht als Fußzeile erkannt hat (Kontaktblock unten auf Bescheiden).
FUSSZEILE = re.compile(r"^(Dienstgebäude|Öffnungszeiten|Telefon \+|Bankverbindung|Wir sind auf vielen Wegen)")

STOPPWOERTER = set(
    """der die das den dem des ein eine einer eines einem einen und oder auch noch ist sind war wird werden wurde
    ich mir mich mein meine wir uns unser ihr sie es er man was wie wo wann warum wer welche welcher welches
    wieviel viel viele bis ab von vom zu zum zur im in an am auf aus bei mit nach für über unter vor als
    kann darf muss soll gibt gab hat haben habe dann nur nicht kein keine schon mehr""".split()
)


def falten(text: str) -> str:
    """Kleinschreibung, Umlaute ohne Punkte, ohne Leerzeichen (für den Anker-Vergleich)."""
    t = unicodedata.normalize("NFKD", text.casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", "", t)


# ---------- Dokument vorbereiten ----------


def bereinigen(doc: DoclingDocument) -> int:
    """Nicht erkannte Fußzeilen zu page_footer im Furniture-Layer machen. Gibt die Anzahl zurück."""
    n = 0
    for t in doc.texts:
        if t.label == DocItemLabel.TEXT and FUSSZEILE.match(t.text.strip()):
            t.label = DocItemLabel.PAGE_FOOTER
            t.content_layer = ContentLayer.FURNITURE
            n += 1
    return n


class OhneBilder(ChunkingSerializerProvider):
    """Bilder (und damit Kurzbeschreibungen wie „QR code“) nicht serialisieren, Tabellen wahlweise als Markdown."""

    def __init__(self, markdown_tabellen: bool):
        self.markdown_tabellen = markdown_tabellen

    def get_serializer(self, doc: DoclingDocument) -> ChunkingDocSerializer:
        labels = set(MarkdownParams().labels) - {DocItemLabel.PICTURE}
        kw = {"table_serializer": MarkdownTableSerializer()} if self.markdown_tabellen else {}
        return ChunkingDocSerializer(doc=doc, params=MarkdownParams(labels=labels), **kw)


@dataclass
class Chunk:
    nr: int
    text: str  # wird angezeigt
    einbettung: str  # geht ins Embedding
    ueberschriften: list[str]
    seiten: list[int]
    rahmen: dict[int, list[list[float]]] = field(default_factory=dict)  # Seite -> [l, o, r, u] in 0..1, oben links
    kontakt: bool = False


def rahmen_von(items, doc: DoclingDocument) -> dict[int, list[list[float]]]:
    out: dict[int, set[tuple]] = {}
    for it in items:
        for p in it.prov:
            groesse = doc.pages[p.page_no].size
            b = p.bbox.to_top_left_origin(page_height=groesse.height)
            box = (
                round(b.l / groesse.width, 4),
                round(b.t / groesse.height, 4),
                round(b.r / groesse.width, 4),
                round(b.b / groesse.height, 4),
            )
            out.setdefault(p.page_no, set()).add(box)
    return {s: [list(b) for b in sorted(v)] for s, v in sorted(out.items())}


def chunks_bauen(
    doc: DoclingDocument, tokenizer, max_tokens: int, markdown_tabellen: bool, mit_kontext: bool
) -> list[Chunk]:
    tok = HuggingFaceTokenizer(tokenizer=tokenizer, max_tokens=max_tokens)
    chunker = HybridChunker(tokenizer=tok, merge_peers=True, serializer_provider=OhneBilder(markdown_tabellen))
    res: list[Chunk] = []
    for c in chunker.chunk(doc):
        if not c.text.strip():
            continue
        rahmen = rahmen_von(c.meta.doc_items, doc)
        res.append(
            Chunk(
                len(res),
                c.text,
                chunker.contextualize(c) if mit_kontext else c.text,
                list(c.meta.headings or []),
                sorted(rahmen),
                rahmen,
            )
        )
    # Kontakt-Chunks: je Seite die Fußzeilen (Adresse, Telefon, Öffnungszeiten, Bank)
    je_seite: dict[int, list] = {}
    for t in doc.texts:
        if t.label == DocItemLabel.PAGE_FOOTER and t.prov and FUSSZEILE.match(t.text.strip()):
            je_seite.setdefault(t.prov[0].page_no, []).append(t)
    for seite, items in sorted(je_seite.items()):
        text = "\n".join(t.text for t in items)
        rahmen = rahmen_von(items, doc)
        res.append(
            Chunk(
                len(res),
                text,
                "Kontakt\n" + text if mit_kontext else text,
                ["Kontakt"],
                sorted(rahmen),
                rahmen,
                kontakt=True,
            )
        )
    return res


# ---------- Suche ----------


def fts_anfrage(frage: str, trigram: bool) -> str:
    woerter = [w.strip(".,?-") for w in re.findall(r"[\wäöüÄÖÜß§./,-]+", frage.casefold())]
    woerter = [w for w in woerter if w and w not in STOPPWOERTER]
    if trigram:
        teile = [f'"{w}"' for w in woerter if len(w) >= 3]
    else:
        teile = [f'"{w}"*' for w in woerter if len(w) >= 2]
    return " OR ".join(teile)


class FtsIndex:
    def __init__(self, chunks: list[Chunk], trigram: bool):
        self.trigram = trigram
        tokenizer = "trigram remove_diacritics 1" if trigram else "unicode61 remove_diacritics 2"
        self.db = sqlite3.connect(":memory:")
        self.db.execute(f"CREATE VIRTUAL TABLE c USING fts5(text, tokenize='{tokenizer}')")
        self.db.executemany("INSERT INTO c(rowid, text) VALUES (?, ?)", [(c.nr, c.einbettung) for c in chunks])

    def suche(self, frage: str, n: int = 20) -> list[int]:
        q = fts_anfrage(frage, self.trigram)
        if not q:
            return []
        rows = self.db.execute("SELECT rowid FROM c WHERE c MATCH ? ORDER BY bm25(c) LIMIT ?", (q, n)).fetchall()
        return [r[0] for r in rows]


def rrf(*listen: list[int]) -> list[int]:
    punkte: dict[int, float] = {}
    for liste in listen:
        for rang, nr in enumerate(liste):
            punkte[nr] = punkte.get(nr, 0.0) + 1.0 / (RRF_K + rang + 1)
    return sorted(punkte, key=lambda k: -punkte[k])


# ---------- Bewertung ----------


def ist_richtig(chunk: Chunk, frage: dict) -> bool:
    return bool(set(chunk.seiten) & set(frage["seiten"])) and falten(frage["anker"]) in falten(chunk.text)


def bewerten(
    rangliste: dict[int, list[int]], chunks: list[Chunk], fragen: list[dict], seiten_dok: dict[str, str]
) -> dict:
    mit = [f for f in fragen if f["seiten"]]
    h1 = h3 = mrr = dok1 = 0.0
    for f in mit:
        liste = rangliste[f["id"]][:10]
        treffer = [i for i, nr in enumerate(liste) if ist_richtig(chunks[nr], f)]
        if treffer:
            mrr += 1 / (treffer[0] + 1)
            h1 += treffer[0] == 0
            h3 += treffer[0] < 3
        soll_dok = {seiten_dok[str(s)] for s in f["seiten"]}
        if liste and {seiten_dok[str(s)] for s in chunks[liste[0]].seiten} & soll_dok:
            dok1 += 1
    n = len(mit)
    return {
        "hit1": h1 / n,
        "recall3": h3 / n,
        "mrr": mrr / n,
        "dok1": dok1 / n,
        "n": n,
        "hit1_roh": int(h1),
        "recall3_roh": int(h3),
    }


# ---------- HTML ----------


def html_bauen(pfad: Path, ergebnisse: list[dict], beste: dict, fragen: list[dict], bilder: list[Path]) -> None:
    chunks: list[Chunk] = beste["chunks"]
    rl = beste["ranglisten"][beste["beste_suche"]]
    css = """body{font:14px/1.45 system-ui;margin:24px;max-width:1200px;color:#222}table{border-collapse:collapse}
    td,th{border:1px solid #ccc;padding:4px 8px;text-align:right}th{background:#f3f3f3}td:first-child{text-align:left}
    .ok{color:#17803d;font-weight:600}.no{color:#b42318;font-weight:600}.chunk{border:1px solid #ddd;margin:10px 0;padding:8px;display:flex;gap:12px}
    .seite{position:relative;width:260px;flex:none}.seite img{width:100%;display:block;border:1px solid #ccc}
    .box{position:absolute;border:2px solid #e8590c;background:rgba(232,89,12,.12)}pre{white-space:pre-wrap;margin:0;font-size:12px}
    .meta{color:#666;font-size:12px}details{margin:6px 0}"""
    h = [
        f"<!DOCTYPE html><html lang='de'><meta charset='utf-8'><title>Such-Prototyp</title><style>{css}</style><body>",
        "<h1>Such-Prototyp: Chunks und Suche (10 Seiten, nur OCR, kein Gemma)</h1>",
        "<h2>Varianten</h2><table><tr><th>Variante</th><th>Chunks</th><th>Tokens Median</th><th>Embedding s</th>"
        "<th>Suche</th><th>Hit@1</th><th>Recall@3</th><th>MRR</th><th>Dokument@1</th></tr>",
    ]
    for e in ergebnisse:
        for suche, m in e["metriken"].items():
            fett = " style='background:#fff4e5'" if e is beste and suche == beste["beste_suche"] else ""
            h.append(
                f"<tr{fett}><td>{html.escape(e['name'])}</td><td>{len(e['chunks'])}</td><td>{e['tok_median']}</td>"
                f"<td>{e['zeit_emb']:.1f}</td><td>{suche}</td><td>{m['hit1_roh']}/{m['n']}</td>"
                f"<td>{m['recall3_roh']}/{m['n']}</td><td>{m['mrr']:.2f}</td><td>{m['dok1']:.2f}</td></tr>"
            )
    h.append("</table>")
    h.append(f"<h2>Fragen, beste Variante: {html.escape(beste['name'])}, Suche {beste['beste_suche']}</h2>")
    for f in fragen:
        liste = rl[f["id"]][:3]
        marken = []
        for nr in liste:
            c = chunks[nr]
            ok = ist_richtig(c, f) if f["seiten"] else None
            cls = "ok" if ok else ("no" if ok is False else "meta")
            marken.append(f"<span class='{cls}'>#{nr} S.{','.join(map(str, c.seiten))}</span>")
        h.append(f"<details><summary>[{f['art']}] {html.escape(f['frage'])} → {' · '.join(marken)}</summary>")
        for nr in liste:
            h.append(f"<pre>#{nr}: {html.escape(chunks[nr].text[:400])}</pre><hr>")
        h.append("</details>")
    h.append(f"<h2>Alle Chunks der besten Variante ({len(chunks)})</h2>")
    for c in chunks:
        h.append("<div class='chunk'>")
        for s in c.seiten[:2]:
            bild = bilder[s - 1].as_uri() if s - 1 < len(bilder) else ""
            boxen = "".join(
                f"<div class='box' style='left:{b[0] * 100:.2f}%;top:{b[1] * 100:.2f}%;"
                f"width:{(b[2] - b[0]) * 100:.2f}%;height:{(b[3] - b[1]) * 100:.2f}%'></div>"
                for b in c.rahmen[s]
            )
            h.append(f"<div class='seite'><img src='{bild}'>{boxen}<div class='meta'>Seite {s}</div></div>")
        h.append(
            f"<div><div class='meta'>#{c.nr} · Seiten {c.seiten} · Überschriften: "
            f"{html.escape(' › '.join(c.ueberschriften) or '–')}</div><pre>{html.escape(c.text)}</pre></div></div>"
        )
    h.append("</body></html>")
    pfad.write_text("\n".join(h), encoding="utf-8")


# ---------- Ablauf ----------


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dokument", required=True, type=Path)
    ap.add_argument("--fragen", required=True, type=Path)
    ap.add_argument("--bilder", required=True, type=Path)
    ap.add_argument("--aus", required=True, type=Path)
    a = ap.parse_args()
    a.aus.mkdir(parents=True, exist_ok=True)

    import torch
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer

    katalog = json.loads(a.fragen.read_text())
    fragen, seiten_dok = katalog["fragen"], katalog["seiten_dokument"]
    hf_tok = AutoTokenizer.from_pretrained(MODELL)
    geraet = "mps" if torch.backends.mps.is_available() else "cpu"
    t0 = time.perf_counter()
    modell = SentenceTransformer(MODELL, device=geraet, model_kwargs={"torch_dtype": torch.float16})
    print(f"Modell geladen auf {geraet} in {time.perf_counter() - t0:.1f} s")
    t0 = time.perf_counter()
    q_emb = modell.encode([f["frage"] for f in fragen], normalize_embeddings=True, batch_size=32)
    print(f"{len(fragen)} Fragen eingebettet in {time.perf_counter() - t0:.2f} s")

    doc = DoclingDocument.load_from_json(a.dokument)
    print(f"Nicht erkannte Fußzeilen umetikettiert: {bereinigen(doc)}")

    ergebnisse = []
    for max_tokens in (256, 512):
        for md in (False, True):
            for kontext in (True, False):
                name = f"{max_tokens} Tokens, Tabellen {'Markdown' if md else 'Tripel'}, {'mit' if kontext else 'ohne'} Überschriften"
                chunks = chunks_bauen(doc, hf_tok, max_tokens, md, kontext)
                tok_n = sorted(len(hf_tok(c.einbettung, add_special_tokens=False)["input_ids"]) for c in chunks)
                t0 = time.perf_counter()
                emb = modell.encode([c.einbettung for c in chunks], normalize_embeddings=True, batch_size=16)
                zeit = time.perf_counter() - t0
                sims = q_emb @ emb.T
                dense = {f["id"]: list(np.argsort(-sims[i])[:20]) for i, f in enumerate(fragen)}
                dense = {k: [int(x) for x in v] for k, v in dense.items()}
                ranglisten = {"vektor": dense}
                for tri in (True, False):
                    idx = FtsIndex(chunks, tri)
                    fts = {f["id"]: idx.suche(f["frage"]) for f in fragen}
                    tag = "trigram" if tri else "unicode61"
                    ranglisten[f"fts_{tag}"] = fts
                    ranglisten[f"hybrid_{tag}"] = {k: rrf(dense[k], fts[k]) for k in dense}
                metriken = {s: bewerten(r, chunks, fragen, seiten_dok) for s, r in ranglisten.items()}
                top_ohne = [float(sims[i].max()) for i, f in enumerate(fragen) if not f["seiten"]]
                top_mit = [float(sims[i].max()) for i, f in enumerate(fragen) if f["seiten"]]
                e = {
                    "name": name,
                    "chunks": chunks,
                    "ranglisten": ranglisten,
                    "metriken": metriken,
                    "zeit_emb": zeit,
                    "tok_median": tok_n[len(tok_n) // 2],
                    "aehnlich_ohne_antwort": top_ohne,
                    "aehnlich_mit_antwort_min": min(top_mit),
                }
                ergebnisse.append(e)
                beste_s = max(metriken, key=lambda s: (metriken[s]["recall3"], metriken[s]["mrr"]))
                m = metriken[beste_s]
                print(
                    f"{name}: {len(chunks)} Chunks, Embedding {zeit:.1f} s ({zeit / len(chunks) * 1000:.0f} ms/Chunk), "
                    f"bestes {beste_s} Hit@1 {m['hit1_roh']}/{m['n']} R@3 {m['recall3_roh']}/{m['n']} MRR {m['mrr']:.2f}"
                )

    for e in ergebnisse:
        e["beste_suche"] = max(e["metriken"], key=lambda s: (e["metriken"][s]["recall3"], e["metriken"][s]["mrr"]))
    beste = max(
        ergebnisse, key=lambda e: (e["metriken"][e["beste_suche"]]["recall3"], e["metriken"][e["beste_suche"]]["mrr"])
    )

    bilder = sorted(a.bilder.glob("*.png"))
    html_bauen(a.aus / "suche_ansicht.html", ergebnisse, beste, fragen, bilder)
    zusammenfassung = [
        {
            "name": e["name"],
            "chunks": len(e["chunks"]),
            "tok_median": e["tok_median"],
            "embedding_s": round(e["zeit_emb"], 2),
            "metriken": e["metriken"],
            "aehnlichkeit_ohne_antwort": [round(x, 3) for x in e["aehnlich_ohne_antwort"]],
            "aehnlichkeit_mit_antwort_min": round(e["aehnlich_mit_antwort_min"], 3),
        }
        for e in ergebnisse
    ]
    (a.aus / "ergebnis.json").write_text(json.dumps(zusammenfassung, indent=1, ensure_ascii=False))
    (a.aus / "chunks_beste.json").write_text(
        json.dumps([c.__dict__ for c in beste["chunks"]], indent=1, ensure_ascii=False)
    )
    print(f"Beste Variante: {beste['name']} mit {beste['beste_suche']}")
    print(f"Ansicht: {a.aus / 'suche_ansicht.html'}")


if __name__ == "__main__":
    main()
