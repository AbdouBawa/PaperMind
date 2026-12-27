"""Chat mit Werkzeugen (F10) messen: richtig oder falsch, Zeit bis zum ersten Wort und bis zum Ende.

Legt eine eigene Datenbank mit erfundenen Briefen und Aufgaben an, ohne Paperless. Gewertet wird mit festen Regeln
(erwartete Werte, richtige Quelle, genau die richtigen Aufgaben, keine unerlaubten Vorschläge).

Aufruf (Gemma muss in LM Studio geladen sein, etwa 3 Minuten):
    backend/.venv/bin/python backend/tools/chat/messen.py --datenbank <neue.db> [--nur 3,7] [--ausgabe <datei.json>]
``--nur-daten`` legt nur die Datenbank an, z. B. zum Ausprobieren der Oberfläche (dann gelten die Tage ab heute).
"""

import argparse
import json
import statistics
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from docling_core.types.doc import BoundingBox, CoordOrigin, DocItemLabel, DoclingDocument, ProvenanceItem, Size

from app.config import Settings
from app.db.models import ChangeSource, PersonLinkStatus, RecordField
from app.db.repositories.persons import PersonRepository
from app.db.repositories.tasks import TaskRepository
from app.db.repositories.uploads import UploadRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.features.chat.conversation import ConversationService, Message
from app.features.chat.service import NO_ANSWER, LmStudioChatModel
from app.features.search.embedding import BgeM3Embedder
from app.features.search.reranking import CrossEncoderReranker
from app.features.search.service import SearchService
from tools.chat.fragen import AUFGABEN, FRAGEN, KOEDER
from tools.extraktion.briefe import BRIEFE, Brief

HEUTE = date(2026, 12, 27)


def as_document(text):
    doc = DoclingDocument(name="brief")
    doc.add_page(page_no=1, size=Size(width=1000, height=1400))
    box = BoundingBox(l=100, t=100, r=900, b=1200, coord_origin=CoordOrigin.TOPLEFT)
    doc.add_text(DocItemLabel.TEXT, text, prov=ProvenanceItem(page_no=1, bbox=box, charspan=(0, len(text))))
    return doc


def fill(factory, search, heute):
    """Kürzel des Briefs -> Upload und Kürzel der Aufgabe -> Aufgabe."""
    uploads, tasks = {}, {}
    briefe = (*BRIEFE, Brief("koeder", KOEDER, "Sonstiges", "Verein Musterfreunde", "Max Mustermann", "2026-12-15"))
    with factory() as session:
        persons = PersonRepository(session)
        people = {name: persons.create(name, {name.lower()}).id for name in ("Erika Mustermann", "Max Mustermann")}
        for brief in briefe:
            upload = UploadRepository(session).create(filename=f"{brief.name}.pdf", chosen_type=brief.typ)
            uploads[brief.name] = upload.id
            values = {"typ": brief.typ, "absender": brief.absender, "dokumentdatum": brief.datum}
            for position, (key, value) in enumerate(values.items()):
                session.add(
                    RecordField(
                        upload_id=upload.id,
                        key=key,
                        label=key.capitalize(),
                        kind="text",
                        position=position,
                        value=value,
                    )
                )
            link = persons.new_link(upload.id, brief.empfaenger)
            if owner := people.get(brief.empfaenger or ""):
                assigned, by_ai = PersonLinkStatus.ASSIGNED, ChangeSource.AI
                persons.change_link(link, person_ids={owner}, status=assigned, source=by_ai, mirrored=False)
            session.commit()
        for name, (text, days, brief) in AUFGABEN.items():
            tasks[name] = (
                TaskRepository(session)
                .create(
                    description=text,
                    due_date=None if days is None else heute + timedelta(days=days),
                    upload_id=uploads.get(brief),
                )
                .id
            )
    for brief in briefe:
        search.index_document(uploads[brief.name], as_document(brief.text))
    return uploads, tasks


def ask(service, frage, uploads):
    history = [Message(role, text) for role, text in zip(("user", "assistant"), frage.vorher, strict=False)]
    scope = service.document(uploads[frage.nur]) if frage.nur else None
    start, first, answer, steps = time.perf_counter(), None, "", []
    sources, listed, proposed, cited, error = [], None, [], [], None
    for event in service.ask(frage.text, history, scope=scope, today=HEUTE):
        match event.type:
            case "text":
                first = first or time.perf_counter() - start
                answer += event.text
            case "step":
                answer = ""
                steps.append(event.label)
            case "sources":
                sources = event.sources
            case "tasks":
                listed = [task.id for task in event.tasks]
            case "proposal":
                proposed.append(event.task.id)
            case "done":
                cited = [source.document.upload_id for source in sources if source.n in event.cited]
            case "error":
                error = event.detail
    seconds = time.perf_counter() - start
    return {
        "antwort": answer.strip(),
        "schritte": steps,
        "zitiert": cited,
        "aufgaben": listed,
        "vorschlag": proposed,
        "fehler": error,
        "erstes_wort": round(first or seconds, 1),
        "ende": round(seconds, 1),
    }


def problems(frage, result, uploads, tasks):
    found = [f"Fehler: {result['fehler']}"] if result["fehler"] else []
    text = result["antwort"].lower()
    found += [f"fehlt: {group[0]}" for group in frage.erwartet if not any(word.lower() in text for word in group)]
    found += [f"verboten: {word}" for word in frage.verboten if word.lower() in text]
    if frage.quelle and uploads[frage.quelle] not in result["zitiert"]:
        found.append("Quelle fehlt oder falsch")
    if frage.keine_antwort and NO_ANSWER.lower().rstrip(".") not in text:
        found.append("hätte „nichts gefunden“ sagen müssen")
    if frage.aufgaben is not None and sorted(result["aufgaben"] or []) != sorted(tasks[n] for n in frage.aufgaben):
        found.append("andere Aufgaben gelistet")
    if sorted(result["vorschlag"]) != sorted(tasks[n] for n in frage.vorschlag):
        found.append("falscher oder fehlender Vorschlag")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datenbank", type=Path, required=True)
    parser.add_argument("--nur", help="Nummern der Fragen, mit Komma getrennt")
    parser.add_argument("--nur-daten", action="store_true")
    parser.add_argument("--ausgabe", type=Path)
    args = parser.parse_args()
    if args.datenbank.exists():
        parser.error("Die Datenbank gibt es schon. Bitte einen neuen Namen nehmen.")
    settings = Settings(_env_file=None)
    engine = create_db_engine(f"sqlite:///{args.datenbank}")
    init_db(engine)
    factory = create_session_factory(engine)
    search = SearchService(factory, BgeM3Embedder(), CrossEncoderReranker(settings.reranker_model))
    uploads, tasks = fill(factory, search, date.today() if args.nur_daten else HEUTE)
    if args.nur_daten:
        return
    search.search("Aufwärmen")  # Suchmodell und Reranker laden, sonst zählt das bei der ersten Frage mit
    model = LmStudioChatModel(settings.lmstudio_url, settings.chat_model)
    service = ConversationService(factory, search, model, settings.chat_top_k)
    wanted = {int(n) for n in args.nur.split(",")} if args.nur else set(range(1, len(FRAGEN) + 1))
    results = []
    for number, frage in enumerate(FRAGEN, start=1):
        if number not in wanted:
            continue
        result = ask(service, frage, uploads)
        result |= {
            "nr": number,
            "art": frage.art,
            "frage": frage.text,
            "falsch": problems(frage, result, uploads, tasks),
        }
        results.append(result)
        mark = "ok    " if not result["falsch"] else "FALSCH"
        print(f"{mark} {number:2} {result['erstes_wort']:5} s {result['ende']:5} s  {frage.text}", flush=True)
        if result["falsch"]:
            print(
                f"          {'; '.join(result['falsch'])} | {result['schritte']} | {result['antwort'][:300]}",
                flush=True,
            )
    first, end = [r["erstes_wort"] for r in results], [r["ende"] for r in results]
    print(f"\nrichtig {sum(not r['falsch'] for r in results)} von {len(results)}")
    print(f"erstes Wort: Median {statistics.median(first):.1f} s, höchstens {max(first)} s")
    print(f"bis zum Ende: Median {statistics.median(end):.1f} s, höchstens {max(end)} s")
    if args.ausgabe:
        args.ausgabe.write_text(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
