"""Aufgaben aus Fristen (F07): anlegen, markieren, bei neuer Auswertung nichts Menschliches überschreiben."""

from datetime import UTC, date, datetime, timedelta

import pytest

from app.db.models import Extraction, ExtractionStatus, UploadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.features.tasks.deadlines import DeadlineTasks, FoundDeadline

TODAY = date(2026, 12, 27)
PAY = FoundDeadline("Rechnung zahlen", date(2027, 1, 15), None, None, certain=True)
OBJECT = FoundDeadline(
    "Widerspruch einlegen", date(2027, 1, 31), "innerhalb eines Monats", "ab 27.12.2026 + 1 Monat(e)", certain=False
)


@pytest.fixture
def evaluate(client):
    """Tut so, als hätte die KI den Upload ausgewertet."""

    def _evaluate(*found, upload_id=None, document_id=50, today=TODAY):
        with client.app.state.session_factory() as session:
            uploads = UploadRepository(session)
            upload = uploads.get(upload_id) if upload_id else uploads.create(filename="a.pdf", chosen_type="Rechnung")
            upload.paperless_doc_id = document_id
            upload.status = UploadStatus.DONE.value if document_id else UploadStatus.PROCESSING.value
            session.commit()
            DeadlineTasks(session).apply(upload, list(found), today)
            return upload.id

    return _evaluate


def tasks_of(client, **params):
    return client.get("/api/tasks", params=params).json()


def test_sichere_frist_wird_ohne_klick_zur_aufgabe(client, evaluate):
    evaluate(PAY)

    [task] = tasks_of(client, doc_id=50)
    assert task["description"] == "Rechnung zahlen" and task["due_date"] == "2027-01-15"
    assert task["source"] == "ki" and task["needs_review"] is False and task["explanation"] is None


@pytest.mark.parametrize(
    ("deadline", "reason"),
    [
        (OBJECT, "Berechnet aus „innerhalb eines Monats“: ab 27.12.2026 + 1 Monat(e)"),
        (FoundDeadline("Zahlen", TODAY - timedelta(days=1), None, None, certain=True), "Vergangenheit"),
        (FoundDeadline("Kündigen", None, None, None, certain=False), "Kein Datum im Brief"),
        (FoundDeadline("Zahlen", None, "15.01.", None, certain=False), "Kein vollständiges Datum im Brief: „15.01.“"),
        (FoundDeadline("Zahlen", date(2027, 2, 1), None, None, certain=False), "nicht im gelesenen Text"),
    ],
)
def test_unsichere_fristen_sind_markiert_und_begruendet(client, evaluate, deadline, reason):
    evaluate(deadline)

    [task] = tasks_of(client)
    assert task["needs_review"] is True and reason in task["explanation"]


def test_heute_faellig_ist_nicht_vergangen(client, evaluate):
    evaluate(FoundDeadline("Zahlen", TODAY, None, None, certain=True))
    assert tasks_of(client)[0]["needs_review"] is False


@pytest.mark.parametrize("change", [{"confirmed": True}, {"due_date": "2027-02-02"}, {"description": "Neu"}])
def test_bearbeiten_oder_stimmt_so_entfernt_die_markierung(client, evaluate, change):
    evaluate(OBJECT)
    task = tasks_of(client)[0]

    changed = client.patch(f"/api/tasks/{task['id']}", json=change).json()

    assert changed["needs_review"] is False and changed["explanation"] == task["explanation"]


def test_unsichere_frist_steht_unter_pruefen_bis_sie_stimmt(client, evaluate):
    upload_id = evaluate(OBJECT)
    with client.app.state.session_factory() as session:
        ExtractionRepository(session).set(upload_id, ExtractionStatus.DONE, doc_type="Rechnung", result_json="{}")
    assert [item["upload_id"] for item in client.get("/api/review").json()] == [upload_id]

    client.patch(f"/api/tasks/{tasks_of(client)[0]['id']}", json={"confirmed": True})

    assert client.get("/api/review").json() == []


def test_abhaken_laesst_die_markierung_stehen(client, evaluate):
    evaluate(OBJECT)
    task = tasks_of(client)[0]
    assert client.patch(f"/api/tasks/{task['id']}", json={"status": "erledigt"}).json()["needs_review"] is True


def test_neue_auswertung_macht_keine_doppelten(client, evaluate):
    upload_id = evaluate(PAY, OBJECT)
    before = [task["id"] for task in tasks_of(client)]

    evaluate(OBJECT, FoundDeadline("Den Betrag überweisen", PAY.due_date, None, None, True), upload_id=upload_id)

    after = tasks_of(client)
    assert [task["id"] for task in after] == before
    assert after[0]["description"] == "Den Betrag überweisen"


def test_neue_auswertung_laesst_menschliches_in_ruhe(client, evaluate):
    third = FoundDeadline("Termin bestätigen", date(2027, 3, 1), None, None, True)
    upload_id = evaluate(PAY, OBJECT, third)
    pay, objection, confirm = tasks_of(client)
    client.patch(f"/api/tasks/{pay['id']}", json={"description": "Mit Mama reden", "due_date": "2027-01-10"})
    client.patch(f"/api/tasks/{objection['id']}", json={"status": "erledigt"})
    client.delete(f"/api/tasks/{confirm['id']}")

    evaluate(PAY, OBJECT, third, upload_id=upload_id)

    left = tasks_of(client)
    assert [(task["description"], task["due_date"], task["status"]) for task in left] == [
        ("Mit Mama reden", "2027-01-10", "offen"),
        ("Widerspruch einlegen", "2027-01-31", "erledigt"),
    ]
    assert client.get("/api/tasks?doc_id=50&status=erledigt").json()[0]["id"] == objection["id"]


def test_unberuehrtes_verschwindet_wenn_es_die_frist_nicht_mehr_gibt(client, evaluate):
    upload_id = evaluate(PAY, OBJECT)
    evaluate(PAY, upload_id=upload_id)
    assert [task["description"] for task in tasks_of(client)] == ["Rechnung zahlen"]


def test_zwei_fristen_am_selben_tag_bleiben_zwei(client, evaluate):
    papers = FoundDeadline("Unterlagen einreichen", PAY.due_date, None, None, True)
    upload_id = evaluate(PAY)
    evaluate(papers, PAY, upload_id=upload_id)
    assert {task["description"] for task in tasks_of(client)} == {"Rechnung zahlen", "Unterlagen einreichen"}


def test_dokument_kommt_nach_dem_import_an_die_aufgabe(client, evaluate, paperless_mock):
    upload_id = evaluate(PAY, document_id=None)
    assert tasks_of(client, upload_id=upload_id)[0]["paperless_doc_id"] is None
    with client.app.state.session_factory() as session:
        UploadRepository(session).get(upload_id).paperless_task_id = "t1"
        session.commit()
    paperless_mock.get("/api/tasks/").respond(
        json={
            "count": 1,
            "next": None,
            "previous": None,
            "results": [{"task_id": "t1", "status": "success", "related_document_ids": [77]}],
        }
    )

    client.get(f"/api/uploads/{upload_id}")

    assert [task["description"] for task in tasks_of(client, doc_id=77)] == ["Rechnung zahlen"]


def test_abgelehnter_import_nimmt_nur_unberuehrte_aufgaben_mit(client, evaluate):
    upload_id = evaluate(PAY, OBJECT)
    kept = tasks_of(client)[0]
    client.patch(f"/api/tasks/{kept['id']}", json={"priority": "hoch"})
    with client.app.state.session_factory() as session:
        UploadRepository(session).discard_derived(upload_id, "abgelehnt")
    assert [task["id"] for task in tasks_of(client)] == [kept["id"]]


def test_altbestand_bekommt_aufgaben_genau_einmal(client):
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).create(filename="alt.pdf", chosen_type="Rechnung")
        ExtractionRepository(session).set(
            upload.id,
            ExtractionStatus.DONE,
            doc_type="Rechnung",
            result_json='{"deadlines": [{"beschreibung": "Zahlen", "art": "festes_datum", "faellig_am": "2027-01-15",'
            ' "regel": null, "quelle": "Seite 1", "konfidenz": 0.95, "berechnung": null}]}',
        )
        session.get(Extraction, upload.id).tasks_created = False
        session.commit()

    service = client.app.state.extraction_service
    assert service.apply_missing_tasks() == 1
    client.delete(f"/api/tasks/{tasks_of(client)[0]['id']}")

    assert service.apply_missing_tasks() == 0
    assert tasks_of(client) == []


def test_nachtragen_rechnet_vom_tag_der_auswertung(client):
    """Die Frist lag damals in der Zukunft und war sicher, das bleibt so."""
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).create(filename="alt.pdf", chosen_type="Rechnung")
        row = ExtractionRepository(session).set(
            upload.id,
            # Eine spätere neue Auswertung ist gescheitert, das alte Ergebnis steht noch da
            ExtractionStatus.FAILED,
            result_json='{"deadlines": [{"beschreibung": "Zahlen", "faellig_am": "2026-11-15", "konfidenz": 0.95}]}',
            updated_at=datetime(2026, 11, 1, tzinfo=UTC),
        )
        client.app.state.extraction_service.apply_missing_tasks()
        session.refresh(row)
        assert row.updated_at.date() == date(2026, 11, 1)
    assert tasks_of(client)[0]["needs_review"] is False


def test_stats_zaehlen_geloeschte_ki_aufgaben_nicht(client, evaluate, paperless_mock):
    paperless_mock.get("/api/documents/").respond(json={"count": 0, "results": []})
    evaluate(PAY)
    client.delete(f"/api/tasks/{tasks_of(client)[0]['id']}")
    assert client.get("/api/stats").json()["tasks_open"] == 0
