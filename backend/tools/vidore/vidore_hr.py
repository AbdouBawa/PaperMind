"""Vergleich mit einem veröffentlichten Test: ViDoRe V3, Teil HR (ACL 2026, CC BY 4.0), nur die Suche.

Weg A: Der Datensatz liefert zu jeder der 1.110 Seiten schon gelesenen Text (Markdown, von NVIDIAs Extraktion).
Dieser Text geht durch dasselbe Chunking und dieselbe Suche wie in der App. Bewertet wird automatisch mit den
Musterlösungen (qrels), NDCG@10 auf Seitenebene, Gewinn = Relevanzstufe (wie pytrec_eval in MTEB).
Eine Seite zählt mit ihrem besten Abschnitt. Lesen mit LightOnOCR wird hier nicht gemessen.

Aufruf (vom Projektordner, Daten in backend/data/testsets/vidore-v3-hr/, dort auch Index und Ergebnis):
  PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.vidore.vidore_hr [--ohne-reranker]
"""

from __future__ import annotations

import argparse
import io
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/ für „app“

DATEN = Path(__file__).resolve().parents[2] / "data" / "testsets" / "vidore-v3-hr"
K = 10
PAPER = {"BGE-M3, ganze Seite, alle Sprachen (Paper)": 42.4}


def ndcg_at_k(ranking: list[int], relevant: dict[int, int], k: int = K) -> float:
    dcg = sum(relevant.get(p, 0) / math.log2(i + 2) for i, p in enumerate(ranking[:k]))
    ideal = sorted(relevant.values(), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def pages_from_chunks(chunk_ids: list[int], page_of: dict[int, int]) -> list[int]:
    """Chunk-Rangliste → Seiten-Rangliste (erste Nennung zählt, also der beste Abschnitt je Seite)."""
    seen: list[int] = []
    for cid in chunk_ids:
        page = page_of[cid]
        if page not in seen:
            seen.append(page)
    return seen


def lade_daten():
    import pyarrow.parquet as pq

    corpus = pq.read_table(
        DATEN / "corpus" / "test-00000-of-00001.parquet", columns=["corpus_id", "markdown"]
    ).to_pylist()
    queries = pq.read_table(
        DATEN / "queries" / "test-00000-of-00001.parquet", columns=["query_id", "query", "language"]
    ).to_pylist()
    qrels: dict[int, dict[int, int]] = defaultdict(dict)
    for row in pq.read_table(
        DATEN / "qrels" / "test-00000-of-00001.parquet", columns=["query_id", "corpus_id", "score"]
    ).to_pylist():
        if row["score"] > 0:
            qrels[row["query_id"]][row["corpus_id"]] = int(row["score"])
    return corpus, queries, qrels


def markdown_zu_dokument(text: str, name: str):
    from docling.datamodel.base_models import DocumentStream, InputFormat
    from docling.document_converter import DocumentConverter

    global _CONVERTER
    if "_CONVERTER" not in globals():
        _CONVERTER = DocumentConverter(allowed_formats=[InputFormat.MD])
    return _CONVERTER.convert(DocumentStream(name=f"{name}.md", stream=io.BytesIO(text.encode()))).document


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ohne-reranker", action="store_true")
    args = parser.parse_args()

    from sqlalchemy import select

    from app.db.models import DocumentChunk
    from app.db.repositories.chunks import ChunkRepository
    from app.db.session import create_db_engine, create_session_factory, init_db
    from app.features.search import service as suche
    from app.features.search.embedding import BgeM3Embedder
    from app.features.search.reranking import CrossEncoderReranker

    t0 = time.perf_counter()
    corpus, queries, qrels = lade_daten()
    queries = [q for q in queries if q["query_id"] in qrels]
    print(
        f"Daten: {len(corpus)} Seiten, {len(queries)} Fragen mit Lösung, {time.perf_counter() - t0:.1f} s", flush=True
    )

    db = DATEN / "index.db"
    neu = not db.exists()
    engine = create_db_engine(f"sqlite:///{db}")
    init_db(engine)
    factory = create_session_factory(engine)
    embedder = BgeM3Embedder()
    embedder.embed(["Aufwärmen"])
    service = suche.SearchService(factory, embedder)

    # 1. Indexieren: jede Seite ein eigener „Upload“ (upload_id = corpus_id + 1, weil 0 nicht als ID taugt)
    if neu:
        t = time.perf_counter()
        leer = 0
        for n, page in enumerate(corpus, start=1):
            text = (page["markdown"] or "").strip()
            if not text:
                leer += 1
                continue
            doc = markdown_zu_dokument(text, f"seite_{page['corpus_id']}")
            service.index_document(page["corpus_id"] + 1, doc)
            if n % 100 == 0:
                print(f"  {n} Seiten indexiert, {time.perf_counter() - t:.0f} s", flush=True)
        print(f"Indexiert: {len(corpus)} Seiten ({leer} ohne Text) in {time.perf_counter() - t:.0f} s", flush=True)
    with factory() as session:
        rows = session.execute(select(DocumentChunk.id, DocumentChunk.upload_id, DocumentChunk.text)).all()
    page_of = {cid: uid - 1 for cid, uid, _ in rows}
    chunk_chars: dict[int, int] = defaultdict(int)
    for _, uid, text in rows:
        chunk_chars[uid - 1] += len(text)
    md_chars = {p["corpus_id"]: len((p["markdown"] or "").strip()) for p in corpus}
    anteil = sum(chunk_chars.values()) / max(1, sum(md_chars.values()))
    print(f"Chunks: {len(rows)}, Text in Chunks / Markdown: {anteil:.2f}", flush=True)

    # 2. Eichung wie im Paper: BGE-M3 auf der ganzen Seite, ohne Chunking
    cache = DATEN / "seiten_vektoren.npy"
    ids = [p["corpus_id"] for p in corpus]
    if cache.exists():
        page_vecs = np.load(cache)
    else:
        t = time.perf_counter()
        page_vecs = embedder.embed([(p["markdown"] or " ")[:30000] for p in corpus])
        np.save(cache, page_vecs)
        print(f"Ganze Seiten eingebettet: {time.perf_counter() - t:.0f} s", flush=True)

    # 3. Fragen
    t = time.perf_counter()
    qvecs = embedder.embed([q["query"] for q in queries])
    print(f"{len(queries)} Fragen eingebettet: {time.perf_counter() - t:.0f} s", flush=True)
    with factory() as session:
        repo = ChunkRepository(session)
        cids, blobs = repo.load_vectors()
    matrix = np.frombuffer(b"".join(blobs), dtype=np.float32).reshape(len(cids), -1)

    reranker_service = None
    if not args.ohne_reranker:
        reranker_service = suche.SearchService(factory, embedder, CrossEncoderReranker("BAAI/bge-reranker-v2-m3"))

    ergebnisse: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    seitenzahl: dict[str, list[int]] = defaultdict(list)
    zeiten: dict[str, float] = defaultdict(float)
    for i, q in enumerate(queries):
        rel = qrels[q["query_id"]]
        lang = q["language"]
        runs: dict[str, list[int]] = {}

        t1 = time.perf_counter()
        runs["seite_vektor"] = [ids[j] for j in np.argsort(-(page_vecs @ qvecs[i]))[:K]]
        zeiten["seite_vektor"] += time.perf_counter() - t1

        t1 = time.perf_counter()
        order = np.argsort(-(matrix @ qvecs[i]))[:300]
        runs["vektor"] = pages_from_chunks([cids[j] for j in order], page_of)[:K]
        zeiten["vektor"] += time.perf_counter() - t1

        t1 = time.perf_counter()
        with factory() as session:
            kw = ChunkRepository(session).keyword_search(suche.build_match_query(q["query"]), 300)
        runs["stichwort"] = pages_from_chunks(kw, page_of)[:K]
        zeiten["stichwort"] += time.perf_counter() - t1

        t1 = time.perf_counter()
        hits = service.search(q["query"], limit=suche.CANDIDATES)
        runs["gemischt_app"] = pages_from_chunks([h.chunk_id for h in hits], page_of)[:K]
        zeiten["gemischt_app"] += time.perf_counter() - t1

        if reranker_service is not None and lang == "german":
            t1 = time.perf_counter()
            hits = reranker_service.search(q["query"], limit=suche.CANDIDATES)
            runs["gemischt_reranker_app"] = pages_from_chunks([h.chunk_id for h in hits], page_of)[:K]
            zeiten["gemischt_reranker_app"] += time.perf_counter() - t1

        for art, ranking in runs.items():
            score = ndcg_at_k(ranking, rel)
            ergebnisse[art][lang].append(score)
            ergebnisse[art]["alle"].append(score)
            seitenzahl[art].append(len(ranking))
        if (i + 1) % 200 == 0:
            print(f"  {i + 1} Fragen, {time.perf_counter() - t:.0f} s", flush=True)

    sprachen = sorted({q["language"] for q in queries})
    tabelle = {
        art: {
            "ndcg10": {s: round(100 * float(np.mean(v)), 1) for s, v in werte.items()},
            "fragen": {s: len(v) for s, v in werte.items()},
            "seiten_im_schnitt": round(float(np.mean(seitenzahl[art])), 1),
            "s_je_frage": round(zeiten[art] / len(werte["alle"]), 3),
        }
        for art, werte in ergebnisse.items()
    }
    ausgabe = {"paper": PAPER, "chunks": len(rows), "text_anteil": round(anteil, 2), "ergebnisse": tabelle}
    (DATEN / "ergebnis.json").write_text(json.dumps(ausgabe, indent=1, ensure_ascii=False))
    print("\nNDCG@10 (×100) | " + " | ".join(["alle"] + sprachen) + " | Seiten | s/Frage")
    for art, z in tabelle.items():
        werte = " | ".join(str(z["ndcg10"].get(s, "-")) for s in ["alle"] + sprachen)
        print(f"{art} | {werte} | {z['seiten_im_schnitt']} | {z['s_je_frage']}")
    print(f"Paper: {PAPER}")
    print(f"Gesamt: {time.perf_counter() - t0:.0f} s, Ergebnis: {DATEN / 'ergebnis.json'}")


if __name__ == "__main__":
    main()
