"""Blinde Auswertung der Suche: Fragen von einer KI, die nur die Seitenbilder kennt, Urteil von einem frischen Richter.

Ablauf und Gründe: ``backend/tools/suche/README.md``. Alle Daten liegen privat unter ``--wurzel``
(Standard ``/Users/abdullah/LokaleKI/auswertung``), nie im Projekt.

Aufruf (vom Projektordner), Schritte nacheinander:
  PY="env PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.suche.auswertung"
  $PY vorbereiten dok4=<pdf> dok1=<ordner mit seite_NN.png> ...
  $PY lesen                      # alle vorbereiteten Dokumente, die noch nicht gelesen sind
  (Fragen schreiben lassen: prompts/fragen_schreiben.md → fragen/<dok>/<autor>__<datum>.json)
  $PY pruefen                    # Fragenkataloge prüfen
  $PY suchen [--reranker MODELL]  # neuer Lauf unter laeufe/<zeit>/, Index wird danach gelöscht
  $PY richter <lauf>             # Aufträge für den Richter schreiben (prompts/richter.md)
  $PY bericht <lauf>             # bericht.md und stichprobe.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/ für „app“

from backend.tools.suche import kennzahlen as kz  # noqa: E402
from backend.tools.suche import ocr_lesen  # noqa: E402

WURZEL = Path("/Users/abdullah/LokaleKI/auswertung")
PROJEKT = Path(__file__).resolve().parents[3]
GRUNDARTEN = ("gemischt", "vektor", "stichwort")
BEREICHE = ("global", "dokument")
TOP = 20  # so viele Treffer werden gespeichert (= Kandidaten des Rerankers), beurteilt werden nur die ersten 5
RICHTER_TOP = 5


def dokumente(w: Path) -> list[str]:
    return sorted(p.name for p in (w / "dokumente").iterdir() if (p / "seiten.pdf").exists())


def lese_pfad(w: Path, dok: str) -> Path:
    return w / "lesen" / dok / ocr_lesen.LESER


def fragen_datei(w: Path, dok: str) -> Path | None:
    dateien = sorted((w / "fragen" / dok).glob("*.json"))
    if len(dateien) > 1:
        raise SystemExit(
            f"Mehrere Fragenkataloge für {dok}: {[d.name for d in dateien]}. Alte nach fragen/_alt/ legen."
        )
    return dateien[0] if dateien else None


def cmd_vorbereiten(w: Path, args) -> None:
    for auftrag in args.quellen:
        dok, pfad = auftrag.split("=", 1)
        info = ocr_lesen.vorbereiten(Path(pfad), w / "dokumente" / dok)
        print(f"{dok}: {info['seiten']} Seiten ({info['quelle']})")


def cmd_lesen(w: Path, args) -> None:
    namen = args.dok or dokumente(w)
    ocr_lesen.lesen([(d, w / "dokumente" / d / "seiten.pdf", lese_pfad(w, d)) for d in namen])


def cmd_pruefen(w: Path, args) -> None:
    ok = True
    for dok in dokumente(w):
        datei = fragen_datei(w, dok)
        if not datei:
            print(f"{dok}: keine Fragen")
            continue
        seiten = json.loads((w / "dokumente" / dok / "info.json").read_text())["seiten"]
        daten = json.loads(datei.read_text())
        fehler = kz.pruefe_fragen(daten, seiten)
        arten = [f["art"] for f in daten.get("fragen", [])]
        print(
            f"{dok}: {len(arten)} Fragen {dict((a, arten.count(a)) for a in kz.ARTEN if a in arten)}"
            + ("" if not fehler else f"\n  FEHLER: " + "\n  FEHLER: ".join(fehler))
        )
        ok &= not fehler
    if not ok:
        raise SystemExit(1)


def _git() -> str:
    rev = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=PROJEKT, capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "backend/app"], cwd=PROJEKT, capture_output=True, text=True
    ).stdout
    return rev + (" (backend/app geändert)" if dirty.strip() else "")


def cmd_suchen(w: Path, args) -> None:
    import numpy as np
    from docling_core.types.doc import DoclingDocument

    from app.db.repositories import ChunkRepository
    from app.db.session import create_db_engine, create_session_factory, init_db
    from app.services import search as suche
    from app.services.embedding import BgeM3Embedder
    from app.services.reranking import CrossEncoderReranker

    namen = [d for d in dokumente(w) if fragen_datei(w, d) and (lese_pfad(w, d) / "dokument.json").exists()]
    if not namen:
        raise SystemExit("Kein Dokument mit Fragen und gelesenem Text.")
    cmd_pruefen(w, args)
    lauf = w / "laeufe" / datetime.now().strftime("%Y-%m-%d_%H%M")
    lauf.mkdir(parents=True)
    db = lauf / "index.db"
    engine = create_db_engine(f"sqlite:///{db}")
    init_db(engine)
    factory = create_session_factory(engine)
    embedder = BgeM3Embedder()
    service = suche.SearchService(factory, embedder)
    t = time.perf_counter()
    embedder.embed(["Aufwärmen"])
    zeiten: dict = {"modell_laden_s": round(time.perf_counter() - t, 1), "indexieren": {}, "reranker": {}}
    print(f"BGE-M3 geladen: {zeiten['modell_laden_s']} s", flush=True)
    rerank = []  # (Suchart, Dienst)
    for modell in args.reranker:
        reranker = CrossEncoderReranker(modell)
        t = time.perf_counter()
        reranker.score("Aufwärmen", ["Aufwärmen"])
        art = "rerank-" + modell.split("/")[-1]
        zeiten["reranker"][art] = {"modell": modell, "laden_s": round(time.perf_counter() - t, 1), "sekunden": 0.0}
        print(f"{modell} geladen: {zeiten['reranker'][art]['laden_s']} s", flush=True)
        rerank.append((art, suche.SearchService(factory, embedder, reranker)))

    upload = {dok: i for i, dok in enumerate(namen, start=1)}
    konfig = {
        "git": _git(),
        "dokumente": {},
        "suche": {"rrf_k": suche.RRF_K, "kandidaten": suche.CANDIDATES, "modell": embedder.model_name},
    }
    texte, fragen = {}, []
    for dok in namen:
        doc = DoclingDocument.load_from_json(lese_pfad(w, dok) / "dokument.json")
        texte[dok] = doc.export_to_markdown()
        t = time.perf_counter()
        anzahl = service.index_document(upload[dok], doc)
        sek = time.perf_counter() - t
        seiten = len(doc.pages)
        zeiten["indexieren"][dok] = {"chunks": anzahl, "sekunden": round(sek, 1), "je_seite": round(sek / seiten, 2)}
        print(
            f"{dok}: {seiten} Seiten, {anzahl} Chunks, indexiert in {sek:.1f} s ({sek / seiten:.2f} s je Seite)",
            flush=True,
        )
        datei = fragen_datei(w, dok)
        roh = datei.read_bytes()
        konfig["dokumente"][dok] = {
            "upload_id": upload[dok],
            "fragen": datei.name,
            "fragen_sha256": hashlib.sha256(roh).hexdigest(),
            "lesen": json.loads((lese_pfad(w, dok) / "lesen.json").read_text()),
        }
        for f in json.loads(roh)["fragen"]:
            fragen.append({"dok": dok, **f})

    t = time.perf_counter()
    with factory() as session:
        repo = ChunkRepository(session)
        for f in fragen:
            qv = embedder.embed([f["frage"]])[0]
            f["ergebnisse"] = {}
            for bereich in BEREICHE:
                uid = upload[f["dok"]] if bereich == "dokument" else None
                hits = service.search(f["frage"], limit=TOP, upload_id=uid)
                f["ergebnisse"][f"gemischt/{bereich}"] = {
                    "ids": [h.chunk_id for h in hits],
                    "top_score": hits[0].score if hits else None,
                }
                ids, blobs = repo.load_vectors(uid)
                cos = np.frombuffer(b"".join(blobs), dtype=np.float32).reshape(len(ids), -1) @ qv
                order = np.argsort(-cos)[:TOP]
                f["ergebnisse"][f"vektor/{bereich}"] = {
                    "ids": [ids[i] for i in order],
                    "top_score": round(float(cos[order[0]]), 4),
                }
                f["ergebnisse"][f"stichwort/{bereich}"] = {
                    "ids": repo.keyword_search(suche.build_match_query(f["frage"]), TOP, uid),
                    "top_score": None,
                }
                for art, dienst in rerank:
                    t1 = time.perf_counter()
                    hits = dienst.search(f["frage"], limit=TOP, upload_id=uid)
                    zeiten["reranker"][art]["sekunden"] += time.perf_counter() - t1
                    f["ergebnisse"][f"{art}/{bereich}"] = {
                        "ids": [h.chunk_id for h in hits],
                        "top_score": round(hits[0].score, 4) if hits else None,
                    }
        dok_von = {v: k for k, v in upload.items()}
        from app.db.models import DocumentChunk
        from sqlalchemy import select

        chunks = {
            c.id: {"dok": dok_von[c.upload_id], "seiten": json.loads(c.pages_json), "text": c.text}
            for c in session.scalars(select(DocumentChunk))
        }
    sek = time.perf_counter() - t
    for art, z in zeiten["reranker"].items():
        z["je_frage"] = round(z["sekunden"] / (len(fragen) * len(BEREICHE)), 3)
        z["sekunden"] = round(z["sekunden"], 1)
        print(f"{art}: {z['je_frage']} s je Suche ({suche.CANDIDATES} Kandidaten)", flush=True)
    zeiten["suchen"] = {"fragen": len(fragen), "sekunden": round(sek, 1), "je_frage": round(sek / len(fragen), 3)}
    print(
        f"{len(fragen)} Fragen × {(len(GRUNDARTEN) + len(rerank)) * len(BEREICHE)} Sucharten in {sek:.1f} s "
        f"({sek / len(fragen):.2f} s je Frage)",
        flush=True,
    )
    konfig["zeiten"] = zeiten
    engine.dispose()
    for endung in ("", "-wal", "-shm", "-journal"):
        Path(f"{db}{endung}").unlink(missing_ok=True)  # Index mit privaten Texten wieder weg
    (lauf / "konfig.json").write_text(json.dumps(konfig, indent=1, ensure_ascii=False))
    (lauf / "treffer.json").write_text(
        json.dumps({"fragen": fragen, "chunks": chunks, "texte": texte}, ensure_ascii=False)
    )
    print(f"Lauf: {lauf}")


def _paare(daten: dict) -> list[dict]:
    """Alle zu beurteilenden Paare (Frage, Chunk): Top 5 jeder Suchart, dazu je Frage eine Negativprobe."""
    rnd = random.Random(42)
    chunks = {int(k): v for k, v in daten["chunks"].items()}
    paare: dict[tuple[str, int], dict] = {}
    for f in daten["fragen"]:
        if f["art"] == "ohne_antwort":
            continue
        key = f"{f['dok']}/{f['id']}"
        for erg in f["ergebnisse"].values():
            for cid in erg["ids"][:RICHTER_TOP]:
                paare.setdefault((key, cid), {"frage": key, "chunk": cid, "kontrolle": False})
        fremd = sorted(c for c, v in chunks.items() if v["dok"] != f["dok"])
        if fremd:
            cid = rnd.choice(fremd)
            paare.setdefault((key, cid), {"frage": key, "chunk": cid, "kontrolle": True})
    liste = list(paare.values())
    rnd.shuffle(liste)
    for i, p in enumerate(liste, start=1):
        p["paar"] = f"p{i:04d}"
    return liste


def cmd_richter(w: Path, args) -> None:
    lauf = Path(args.lauf)
    daten = json.loads((lauf / "treffer.json").read_text())
    chunks = {int(k): v for k, v in daten["chunks"].items()}
    fragen = {f"{f['dok']}/{f['id']}": f for f in daten["fragen"]}
    paare = _paare(daten)
    (lauf / "paare.json").write_text(json.dumps(paare, indent=1))
    # Schon beurteilte Paare (gleiche Frage, Soll-Antwort und Abschnitt) nicht neu richten lassen
    cache = _cache_laden(w)
    bekannt = []
    pakete: dict[str, list] = {}
    for p in paare:
        f = fragen[p["frage"]]
        h = _paar_hash(f, chunks[p["chunk"]]["text"])
        if h in cache:
            bekannt.append({"paar": p["paar"], "enthaelt": cache[h], "grund": "aus Zwischenspeicher"})
            continue
        pakete.setdefault(f["dok"], []).append(
            {
                "paar": p["paar"],
                "frage": f["frage"],
                "soll_antwort": f["antwort"],
                "abschnitt": chunks[p["chunk"]]["text"],
            }
        )
    for dok, liste in pakete.items():
        (lauf / f"auftrag_{dok}.json").write_text(json.dumps({"paare": liste}, indent=1, ensure_ascii=False))
        zeichen = sum(len(x["abschnitt"]) for x in liste)
        print(f"auftrag_{dok}.json: {len(liste)} Paare, ca. {zeichen // 4000} k Tokens Abschnittstext")
    (lauf / "urteile_zwischenspeicher.json").write_text(json.dumps({"urteile": bekannt}, indent=1))
    print(
        f"Gesamt {len(paare)} Paare, davon {len(bekannt)} aus dem Zwischenspeicher. "
        f"Urteile als urteile_<dok>.json in {lauf} ablegen."
    )


def _paar_hash(f: dict, abschnitt: str) -> str:
    return hashlib.sha256("\x1f".join((f["frage"], f["antwort"], abschnitt)).encode()).hexdigest()


def _cache_laden(w: Path) -> dict[str, bool]:
    datei = w / "urteile_zwischenspeicher.json"
    return json.loads(datei.read_text()) if datei.exists() else {}


def _fmt(m: dict) -> str:
    n = m["n"]
    return f"{m['hit1']}/{n} · {m['recall3']}/{n} · {m['recall5']}/{n} · {m['mrr5']:.2f}"


def cmd_bericht(w: Path, args) -> None:
    lauf = Path(args.lauf)
    daten = json.loads((lauf / "treffer.json").read_text())
    konfig = json.loads((lauf / "konfig.json").read_text())
    paare = json.loads((lauf / "paare.json").read_text())
    urteile: dict[str, bool] = {}
    for datei in lauf.glob("urteile_*.json"):
        for u in json.loads(datei.read_text())["urteile"]:
            urteile[u["paar"]] = bool(u["enthaelt"])
    fehlend = [p["paar"] for p in paare if p["paar"] not in urteile]
    if fehlend:
        raise SystemExit(f"{len(fehlend)} Paare ohne Urteil, z. B. {fehlend[:5]}")
    chunks = {int(k): v for k, v in daten["chunks"].items()}
    beleg = {f"{f['dok']}/{f['id']}": f["beleg"] for f in daten["fragen"]}
    streng = {(p["frage"], p["chunk"]): urteile[p["paar"]] for p in paare if not p["kontrolle"]}
    # Obergrenze: Steht der Beleg wörtlich im Abschnitt, zählt er als Treffer, auch wenn der Richter nein sagt.
    # Zu hoch, wenn derselbe Beleg in mehreren Abschnitten steht (z. B. eine Tabellenzeile für mehrere Zeiträume).
    mild = {k: v or kz.beleg_im_text(beleg[k[0]], chunks[k[1]]["text"]) for k, v in streng.items()}
    urteil = streng
    ohne_seite = sum(1 for c in chunks.values() if not c["seiten"])
    mit = [f for f in daten["fragen"] if f["art"] != "ohne_antwort"]
    ohne = [f for f in daten["fragen"] if f["art"] == "ohne_antwort"]

    def rang(f, art):
        key = f"{f['dok']}/{f['id']}"
        # Ein Treffer zählt nur im richtigen Dokument: Der Richter kennt das Dokument nicht, und ähnliche Briefe
        # können dieselbe Antwort enthalten.
        return kz.erster_treffer(
            [urteil[(key, c)] and chunks[c]["dok"] == f["dok"] for c in f["ergebnisse"][art]["ids"][:RICHTER_TOP]],
            RICHTER_TOP,
        )

    z = [
        "# Bericht Such-Auswertung",
        "",
        f"Lauf `{lauf.name}`, Code `{konfig['git']}`, Modell {konfig['suche']['modell']}.",
        f"{len(mit)} Fragen mit Antwort, {len(ohne)} ohne Antwort, {len(konfig['dokumente'])} Dokumente in einem Index.",
        "Treffer = Abschnitt aus dem richtigen Dokument, und der Richter sagt, er belegt die Soll-Antwort (nur Top 5 beurteilt).",
        f"Chunks gesamt {len(chunks)}, davon ohne Seite und Rahmen {ohne_seite}.",
        "",
        "## Alle Fragen (Hit@1 | Recall@3 | Recall@5 | MRR@5)",
        "",
        "| Suchart | global | nur im eigenen Dokument |",
        "|---|---|---|",
    ]
    arten = list(dict.fromkeys(k.split("/")[0] for k in daten["fragen"][0]["ergebnisse"]))
    for art in arten:
        z.append(
            f"| {art} | {_fmt(kz.kennzahlen([rang(f, art + '/global') for f in mit]))} | "
            f"{_fmt(kz.kennzahlen([rang(f, art + '/dokument') for f in mit]))} |"
        )
    z += [
        "",
        "## Gemischt, global: je Dokument und je Fragenart",
        "",
        "| Gruppe | Hit@1 | Recall@3 | Recall@5 | MRR@5 | Dokument@1 |",
        "|---|---|---|---|---|---|",
    ]
    gruppen = [(d, [f for f in mit if f["dok"] == d]) for d in konfig["dokumente"]]
    gruppen += [(a, [f for f in mit if f["art"] == a]) for a in kz.ARTEN if a != "ohne_antwort"]
    for name, fs in gruppen:
        if not fs:
            continue
        m = kz.kennzahlen([rang(f, "gemischt/global") for f in fs])
        d1 = sum(
            bool(f["ergebnisse"]["gemischt/global"]["ids"])
            and chunks[f["ergebnisse"]["gemischt/global"]["ids"][0]]["dok"] == f["dok"]
            for f in fs
        )
        z.append(
            f"| {name} | {m['hit1']}/{m['n']} | {m['recall3']}/{m['n']} | {m['recall5']}/{m['n']} | {m['mrr5']:.2f} | {d1}/{m['n']} |"
        )

    urteil = mild
    m_mild = kz.kennzahlen([rang(f, "gemischt/global") for f in mit])
    urteil = streng
    kontrollen = [urteile[p["paar"]] for p in paare if p["kontrolle"]]
    gleich = [
        (urteil[k])
        for k in urteil
        if kz.beleg_im_text(next(f for f in mit if f"{f['dok']}/{f['id']}" == k[0])["beleg"], chunks[k[1]]["text"])
    ]
    z += [
        "",
        "## Wie verlässlich ist der Richter?",
        "",
        f"- Negativprobe (Abschnitt aus einem fremden Dokument): {sum(kontrollen)} von {len(kontrollen)} fälschlich „enthält“.",
        f"- Abschnitte, in denen der Beleg wörtlich steht: Richter sagt bei {sum(gleich)} von {len(gleich)} „enthält“.",
        f"- Obergrenze (wörtlicher Beleg zählt immer): gemischt, global {_fmt(m_mild)}. Die echte Zahl liegt zwischen Tabelle und Obergrenze:"
        " teils war der Richter streng (Tabellenzeile ohne Zeitraum), teils steht derselbe Beleg in mehreren Abschnitten.",
        "- Die Negativprobe ist leicht (zufälliger Abschnitt aus fremdem Dokument). Falsch-Ja bei ähnlichen Abschnitten ist nicht gemessen.",
        "- Stichprobe zum Selbstprüfen: `stichprobe.md`.",
        "",
    ]

    fehler = [f for f in mit if rang(f, "gemischt/global") is None]
    z += [f"## Verfehlt (gemischt, global, nicht in Top 5): {len(fehler)}", ""]
    for f in fehler:
        im_text = kz.beleg_im_text(f["beleg"], daten["texte"][f["dok"]])
        grund = (
            "Suchfehler (Beleg steht im gelesenen Text)"
            if im_text
            else "Beleg nicht im gelesenen Text (Lesen oder Abschrift)"
        )
        # Obergrenze für einen Reranker: Steht der Beleg in einem der Kandidaten aus dem richtigen Dokument?
        kandidat = any(
            chunks[c]["dok"] == f["dok"] and kz.beleg_im_text(f["beleg"], chunks[c]["text"])
            for c in f["ergebnisse"]["gemischt/global"]["ids"]
        )
        z.append(
            f"- [{f['dok']}/{f['art']}] {f['frage']} → {grund}; Beleg unter den {TOP} Kandidaten: {'ja' if kandidat else 'nein'}"
        )

    rerank_arten = [a for a in arten if a.startswith("rerank-")]
    if rerank_arten:
        z += [
            "",
            "## Reranker gegen gemischt (je Frage, global, Rang des ersten Treffers in den Top 5)",
            "",
            "| Reranker | Gruppe | besser | schlechter | gleich |",
            "|---|---|---|---|---|",
        ]
        for art in rerank_arten:
            for name, fs in [("alle", mit), ("alltag", [f for f in mit if f["art"] == "alltag"])] + [
                (d, [f for f in mit if f["dok"] == d]) for d in konfig["dokumente"]
            ]:
                b = sch = g = 0
                for f in fs:
                    alt, neu = rang(f, "gemischt/global"), rang(f, art + "/global")
                    alt, neu = 99 if alt is None else alt, 99 if neu is None else neu
                    b, sch, g = b + (neu < alt), sch + (neu > alt), g + (neu == alt)
                z.append(f"| {art} | {name} | {b} | {sch} | {g} |")
        z += ["", "Unterschiede unter 3 Fragen sind Zufall.", ""]

    def stat(werte):
        werte = [x for x in werte if x is not None]
        return f"min {min(werte):.3f}, Median {statistics.median(werte):.3f}, max {max(werte):.3f}" if werte else "-"

    rerank_arten = [a for a in arten if a.startswith("rerank-")]

    z += [
        "",
        "## Fragen ohne Antwort: trennt der Score sie ab?",
        "",
        f"- Kosinus des besten Vektortreffers, ohne Antwort: {stat([f['ergebnisse']['vektor/global']['top_score'] for f in ohne])}",
        f"- dasselbe, mit Antwort: {stat([f['ergebnisse']['vektor/global']['top_score'] for f in mit])}",
        *[
            f"- {a}, bester Score ohne Antwort: {stat([f['ergebnisse'][a + '/global']['top_score'] for f in ohne])}; "
            f"mit Antwort: {stat([f['ergebnisse'][a + '/global']['top_score'] for f in mit])}"
            for a in rerank_arten
        ],
        "",
        "## Zeiten",
        "",
    ]
    for dok, d in konfig["dokumente"].items():
        le, ix = d["lesen"], konfig["zeiten"]["indexieren"][dok]
        z.append(
            f"- {dok}: Lesen {le['seiten']} Seiten in {le['sekunden']} s ({le['je_seite']} s je Seite, {le['parallel']} parallel), "
            f"{ix['chunks']} Chunks, Indexieren {ix['sekunden']} s, ohne Position {le['ohne_position']} Textstücke"
        )
    for art, rz in konfig["zeiten"].get("reranker", {}).items():
        z.append(
            f"- {art}: laden {rz['laden_s']} s, {rz['je_frage']} s je Suche (Neuordnen von {TOP} Kandidaten inklusive)"
        )
    s = konfig["zeiten"]["suchen"]
    z.append(
        f"- Suchen: {s['fragen']} Fragen in {s['sekunden']} s ({s['je_frage']} s je Frage, alle 6 Sucharten), BGE-M3 laden {konfig['zeiten']['modell_laden_s']} s"
    )
    (lauf / "bericht.md").write_text("\n".join(z) + "\n")

    # Stichprobe: 10 Ja-Urteile und 10 Nein-Urteile auf Rang 1 verfehlter Fragen (dort irrt ein Richter am ehesten)
    rnd = random.Random(7)
    paar_von = {(p["frage"], p["chunk"]): p for p in paare if not p["kontrolle"]}
    ja = [p for p in paar_von.values() if urteile[p["paar"]]]
    nein = [
        paar_von[(f"{f['dok']}/{f['id']}", f["ergebnisse"]["gemischt/global"]["ids"][0])]
        for f in fehler
        if f["ergebnisse"]["gemischt/global"]["ids"]
    ]
    probe = rnd.sample(ja, min(10, len(ja))) + nein[:10]
    fragen = {f"{f['dok']}/{f['id']}": f for f in daten["fragen"]}
    s = ["# Stichprobe Richter-Urteile (zum Gegenprüfen)", ""]
    for p in probe:
        f = fragen[p["frage"]]
        s += [
            f"## {p['paar']}: {'enthält' if urteile[p['paar']] else 'enthält nicht'}",
            f"Frage: {f['frage']}",
            f"Soll: {f['antwort']}",
            "",
            "```",
            chunks[p["chunk"]]["text"][:600],
            "```",
            "",
        ]
    (lauf / "stichprobe.md").write_text("\n".join(s))
    cache = _cache_laden(w)
    for p in paare:
        cache[_paar_hash(fragen[p["frage"]], chunks[p["chunk"]]["text"])] = urteile[p["paar"]]
    (w / "urteile_zwischenspeicher.json").write_text(json.dumps(cache))
    print("\n".join(z))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wurzel", type=Path, default=WURZEL)
    sub = parser.add_subparsers(dest="schritt", required=True)
    sub.add_parser("vorbereiten").add_argument("quellen", nargs="+", metavar="DOK=PFAD")
    sub.add_parser("lesen").add_argument("dok", nargs="*")
    sub.add_parser("pruefen")
    sub.add_parser("suchen").add_argument("--reranker", action="append", default=[], metavar="MODELL")
    sub.add_parser("richter").add_argument("lauf")
    sub.add_parser("bericht").add_argument("lauf")
    args = parser.parse_args()
    if PROJEKT in args.wurzel.resolve().parents:
        raise SystemExit("Die Wurzel darf nicht im Projekt liegen (private Daten).")
    {
        "vorbereiten": cmd_vorbereiten,
        "lesen": cmd_lesen,
        "pruefen": cmd_pruefen,
        "suchen": cmd_suchen,
        "richter": cmd_richter,
        "bericht": cmd_bericht,
    }[args.schritt](args.wurzel, args)


if __name__ == "__main__":
    main()
