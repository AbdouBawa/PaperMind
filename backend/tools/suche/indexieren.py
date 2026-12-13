"""Echter Durchlauf der Suche im Backend: ein gespeichertes DoclingDocument indexieren und Fragen stellen.

Jedes Dokument wird nach ``seiten_dokument`` aus dem Fragenkatalog geteilt (je Brief ein Upload 1, 2, …), mit dem
echten BGE-M3 indexiert, und alle Fragen werden über den ``SearchService`` des Backends gestellt. Mit mehreren
``--satz`` liegen alle Dokumente im selben Index. Ein Treffer zählt nur im richtigen Dokument, auf der richtigen Seite
und mit dem Anker im Text.
Gemeldet werden Zeiten (Chunking und Einbetten getrennt) und Hit@1, Recall@3, MRR, Dokument@1.

Die Datenbank muss angegeben werden und ist NIE ``papermind.db`` (private Texte, erfundene IDs).

Aufruf (vom Projektordner):
  PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.suche.indexieren \
      --dokument <dokument.json> --fragen <fragen.json> --db <neue-datei.db>
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import unicodedata
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/ für „app“


def fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.casefold())
    return re.sub(r"\s+", "", "".join(c for c in t if not unicodedata.combining(c)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dokument", type=Path, help="Ein DoclingDocument (zusammen mit --fragen)")
    parser.add_argument("--fragen", type=Path)
    parser.add_argument("--satz", action="append", default=[], metavar="NAME:DOKUMENT.json:FRAGEN.json",
                        help="Mehrere Dokumente in einem gemeinsamen Index, beliebig oft angeben")
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--frage", help="Nur diese eine Frage stellen und die Treffer zeigen")
    parser.add_argument("--fehler", action="store_true", help="Bei verfehlten Fragen die Treffer zeigen")
    args = parser.parse_args()
    if args.db.name == "papermind.db":
        sys.exit("Bitte nicht in papermind.db schreiben, eine eigene Datei angeben.")
    if args.db.exists():
        sys.exit(f"{args.db} gibt es schon. Bitte eine neue Datei angeben (es wird nichts überschrieben oder gelöscht).")
    sets = [tuple(x.split(":", 2)) for x in args.satz]
    if args.dokument:
        sets.append(("satz", str(args.dokument), str(args.fragen)))
    if not sets:
        sys.exit("Bitte --dokument und --fragen oder mindestens ein --satz angeben.")

    from docling_core.types.doc import DoclingDocument

    from app.db.session import create_db_engine, create_session_factory, init_db
    from app.services.chunking import chunk_document, prepare_document
    from app.services.embedding import BgeM3Embedder
    from app.services.search import SearchService

    engine = create_db_engine(f"sqlite:///{args.db}")
    init_db(engine)
    embedder = BgeM3Embedder()
    service = SearchService(create_session_factory(engine), embedder)
    t0 = time.perf_counter()
    embedder.embed(["Aufwärmen"])
    tokenizer = embedder.chunk_tokenizer()
    print(f"Modell geladen: {time.perf_counter() - t0:.1f} s")

    upload_no = 0
    all_questions: list[tuple[str, dict, set[int], dict[str, int]]] = []  # (Satz, Frage, richtige Uploads)
    total_pages = 0
    for name, doc_path, q_path in sets:
        catalog = json.loads(Path(q_path).read_text())
        page_to_letter: dict[str, str] = catalog["seiten_dokument"]
        letters = sorted(set(page_to_letter.values()))
        upload_of = {}
        full = DoclingDocument.load_from_json(Path(doc_path))
        for letter in letters:
            upload_no += 1
            upload_of[letter] = upload_no
            pages = {int(p) for p, n in page_to_letter.items() if n == letter}
            total_pages += len(pages)
            # Nur teilen, wenn das Dokument mehrere Briefe enthält: ``filter`` wirft Textstücke ohne Position weg
            # (Listenpunkte, Teile fetter Zeilen). Im Backend wird nie geteilt, dort ist ein Upload ein Dokument.
            whole = pages == set(full.pages)
            part = full if whole else full.filter(page_nrs=pages)
            t0 = time.perf_counter()
            prepare_document(part)
            chunk_document(part, tokenizer)
            t_chunk = time.perf_counter() - t0
            t0 = time.perf_counter()
            count = service.index_document(upload_no, part)
            t_all = time.perf_counter() - t0
            print(f"{name}/{letter} (Upload {upload_no}): {len(pages)} Seiten, {count} Chunks, Chunking {t_chunk:.2f} s "
                  f"({t_chunk / len(pages):.2f} s je Seite), Indexieren gesamt {t_all:.1f} s")
        for q in catalog["fragen"]:
            wanted = {upload_of[page_to_letter[str(p)]] for p in q["seiten"]}
            all_questions.append((name, q, wanted))

    if args.frage:
        for hit in service.search(args.frage, limit=5):
            print(f"- Upload {hit.upload_id} Seiten {hit.pages} Score {hit.score}: {hit.text[:200]!r}")
        return

    stats: dict[str, dict[str, float]] = {}
    t0 = time.perf_counter()
    for name, q, wanted in all_questions:
        hits = service.search(q["frage"], limit=10)
        st = stats.setdefault(name, {"n": 0, "h1": 0, "h3": 0, "mrr": 0.0, "doc1": 0, "ohne": 0, "ohne_top": [],
                                     "s1": 0, "s3": 0})
        if not q["seiten"]:
            st["ohne"] += 1
            if hits:
                st["ohne_top"].append(hits[0].score)
            continue
        ok = [i for i, h in enumerate(hits)
              if h.upload_id in wanted and set(h.pages) & set(q["seiten"]) and fold(q["anker"]) in fold(h.text)]
        st["n"] += 1
        # Ohne Seitenbedingung: richtiges Dokument und Anker im Text (zeigt, ob der Inhalt gefunden wurde)
        free = [i for i, h in enumerate(hits) if h.upload_id in wanted and fold(q["anker"]) in fold(h.text)]
        if free:
            st["s1"] += free[0] == 0
            st["s3"] += free[0] < 3
        if ok:
            st["mrr"] += 1 / (ok[0] + 1)
            st["h1"] += ok[0] == 0
            st["h3"] += ok[0] < 3
        else:
            if args.fehler:
                print(f"\nVERFEHLT [{name}/{q['art']}] {q['frage']}  (Soll: Seiten {q['seiten']}, Anker {q['anker']!r}, "
                      f"Antwort: {q.get('antwort', '')})")
                for h in hits[:3]:
                    print(f"   Upload {h.upload_id} S.{h.pages}: {h.text[:140]!r}")
        st["doc1"] += bool(hits) and hits[0].upload_id in wanted
    elapsed = time.perf_counter() - t0
    print(f"\n{len(all_questions)} Fragen in {elapsed:.1f} s ({elapsed / len(all_questions):.2f} s je Frage), Seiten gesamt: {total_pages}")
    with service._session_factory() as session:  # noqa: SLF001 (Messwerkzeug)
        from sqlalchemy import text as sql
        leer = session.execute(sql("SELECT count(*), sum(seiten = '[]') FROM chunks")).one()
        print(f"Chunks gesamt {leer[0]}, davon ohne Seite und Rahmen: {leer[1]}")
    for name, st in stats.items():
        n = int(st["n"])
        print(f"{name} (ohne Seitenbedingung): Hit@1 {int(st['s1'])}/{n}  Recall@3 {int(st['s3'])}/{n}")
        print(f"{name}: Hit@1 {int(st['h1'])}/{n}  Recall@3 {int(st['h3'])}/{n}  MRR {st['mrr'] / n:.2f}  Dokument@1 {st['doc1'] / n:.2f}"
              f"  | Fragen ohne Antwort: {st['ohne']}, Score des Top-Treffers {[round(x, 3) for x in st['ohne_top']]}")


if __name__ == "__main__":
    main()
