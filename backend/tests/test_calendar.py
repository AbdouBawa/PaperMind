"""Kalender (W02): Termine führen, aus Briefen übernehmen, als .ics ausgeben."""

import json
import logging
from dataclasses import replace
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from icalendar import Calendar

from app.db.repositories.uploads import UploadRepository
from app.features.calendar.appointments import AppointmentEvents, FoundAppointment
from app.features.extraction.model import ExtractionInvalidError
from app.features.extraction.result import build_deadline, extract
from app.features.extraction.service import ExtractionService
from app.features.extraction.text import PageText
from app.features.extraction.values import parse_time, times_in
from tests.doc_helpers import make_letter
from tests.test_extraction import FakeJsonModel, fields_answer

TODAY = date(2026, 12, 27)
DENTIST = FoundAppointment("Zahnarzt: Vorsorge", date(2027, 1, 19), "14:30", None, "Marktplatz 3", certain=True)
BERLIN = ZoneInfo("Europe/Berlin")


@pytest.fixture
def evaluate(client):
    def _evaluate(*found, upload_id=None, document_id=50):
        with client.app.state.session_factory() as session:
            uploads = UploadRepository(session)
            upload = uploads.get(upload_id) if upload_id else uploads.create(filename="a.pdf", chosen_type="Sonstiges")
            upload.paperless_doc_id = document_id
            session.commit()
            AppointmentEvents(session).apply(upload, list(found), TODAY)
            return upload.id

    return _evaluate


def events(client, **params):
    return client.get("/api/calendar/events", params=params).json()


def create(client, **changes):
    return client.post("/api/calendar/events", json={"title": "Zoo", "day": "2027-02-02", **changes})


# ---------------------------------------------------------------- Von Hand


def test_termin_anlegen_aendern_loeschen(client):
    event = create(client, start="09:00", end="15:00", place="Zoo Musterstadt").json()
    assert (event["source"], event["needs_review"]) == ("manuell", False)

    changed = client.patch(f"/api/calendar/events/{event['id']}", json={"start": None, "end": None}).json()
    assert (changed["title"], changed["start"], changed["end"]) == ("Zoo", None, None)

    assert client.delete(f"/api/calendar/events/{event['id']}").status_code == 204
    assert events(client) == []
    assert client.delete(f"/api/calendar/events/{event['id']}").status_code == 404


@pytest.mark.parametrize(
    "wrong",
    [
        {"title": "  "},
        {"day": "2027-02-30"},
        {"start": "9:00"},
        {"start": "25:00"},
        {"end": "10:00"},
        {"start": "10:00", "end": "10:00"},
    ],
)
def test_ungueltige_angaben_werden_abgelehnt(client, wrong):
    assert create(client, **wrong).status_code == 422
    event = create(client).json()
    assert client.patch(f"/api/calendar/events/{event['id']}", json=wrong).status_code == 422


def test_zeitraum_und_reihenfolge(client):
    for day, start in (("2027-02-02", "09:00"), ("2027-02-02", None), ("2027-01-05", "10:00"), ("2027-03-01", None)):
        create(client, day=day, start=start)
    found = events(client, **{"from": "2027-01-06", "to": "2027-02-02"})
    assert [(e["day"], e["start"]) for e in found] == [("2027-02-02", None), ("2027-02-02", "09:00")]


# --------------------------------------------------------------- Aus Briefen


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("14:30", "14:30"), ("10.15 Uhr", "10:15"), ("9 Uhr", "09:00"), ("9", "09:00"), ("mittags", None), (None, None)],
)
def test_uhrzeiten_umrechnen(raw, expected):
    assert parse_time(raw) == expected


def test_betrag_und_datum_sind_keine_uhrzeit():
    assert times_in("Summe 14.30 EUR am 12.10.2026, Aktenzeichen 12:345, um 8.05 Uhr") == ["08:05"]


APPOINTMENT = {"titel": "Vorsorge", "datum": "19.01.2027", "beginn": "14:30 Uhr", "ende": None, "ort": None}
LETTER = "Zahnarztpraxis. Wir erwarten Sie am 19.01.2027 um 14:30 Uhr zur Vorsorge. Zahlen Sie bis 19.01.2027."


def _extract(text, appointments, deadlines=()):
    model = FakeJsonModel({"typ": "Sonstiges"}, fields_answer(fristen=list(deadlines)))
    model.appointments = appointments
    return extract([PageText(1, text)], model)


def test_belegter_termin_ist_sicher_erfundene_uhrzeit_nicht():
    [found] = _extract(LETTER, [APPOINTMENT]).appointments
    assert (found.tag, found.beginn, found.konfidenz) == ("2027-01-19", "14:30", 0.95)
    [wrong] = _extract(LETTER, [{**APPOINTMENT, "beginn": "15:30"}]).appointments
    assert wrong.konfidenz == 0.5
    assert _extract(LETTER, [{**APPOINTMENT, "datum": "demnächst"}]).appointments == []


def test_ohne_uhrzeit_im_text_wird_nicht_gefragt():
    assert _extract("Bitte zahlen Sie bis 15.01.2027.", [APPOINTMENT]).appointments == []


def test_derselbe_termin_steht_nicht_zusaetzlich_als_frist():
    def deadline(text):
        return {"beschreibung": text, "art": "festes_datum", "datum": "19.01.2027", "regel": None}

    result = _extract(
        LETTER,
        [APPOINTMENT],
        [deadline("Termin zur Vorsorge wahrnehmen"), deadline("Unterlagen zur Vorsorge mitbringen")],
    )
    # Was am selben Tag sonst noch zu tun ist, bleibt eine Frist
    assert [d.beschreibung for d in result.deadlines] == ["Unterlagen zur Vorsorge mitbringen"]


def test_unlesbare_terminantwort_verwirft_weder_auswertung_noch_termine(client, evaluate):
    class Broken(FakeJsonModel):
        def complete_json(self, system, user, schema, max_tokens):
            if "termine" in schema["properties"]:
                raise ExtractionInvalidError("kein JSON")
            return super().complete_json(system, user, schema, max_tokens)

    model = Broken({"typ": "Sonstiges"}, fields_answer())
    upload_id = evaluate(DENTIST)
    client.app.state.search_service.index_document(upload_id, make_letter(heading="Praxis", paragraph=LETTER))
    row = ExtractionService(client.app.state.session_factory, model).run(upload_id)
    assert row.status == "fertig" and json.loads(row.result_json)["deadlines"]
    assert [event["title"] for event in events(client)] == ["Zahnarzt: Vorsorge"]


def test_nur_ein_festes_datum_ohne_jahr_wird_zur_regel():
    vague = {"beschreibung": "Antworten", "art": "ohne_datum", "datum": "baldmöglichst", "regel": None}
    assert build_deadline(vague, [PageText(1, LETTER)]).regel is None
    without_year = {**vague, "art": "festes_datum", "datum": "15.01."}
    assert build_deadline(without_year, [PageText(1, LETTER)]).regel == "15.01."


def test_termin_aus_dem_brief_steht_im_kalender(client, evaluate):
    evaluate(DENTIST)
    [event] = events(client)
    assert (event["title"], event["day"], event["start"]) == ("Zahnarzt: Vorsorge", "2027-01-19", "14:30")
    assert (event["source"], event["paperless_doc_id"], event["needs_review"]) == ("ki", 50, False)


@pytest.mark.parametrize("doubtful", [replace(DENTIST, certain=False), replace(DENTIST, day=date(2026, 12, 1))])
def test_unsicherer_termin_ist_markiert_bis_er_stimmt(client, evaluate, doubtful):
    evaluate(doubtful)
    [event] = events(client)
    assert event["needs_review"] is True and event["explanation"]
    assert client.patch(f"/api/calendar/events/{event['id']}", json={"confirmed": True}).json()["needs_review"] is False


def test_neue_auswertung_laesst_menschliches_in_ruhe(client, evaluate):
    exam = FoundAppointment("Prüfung Mathematik", date(2027, 2, 8), "09:00", None, None, True)
    other = replace(exam, title="Prüfung Programmieren", start="13:30")
    upload_id = evaluate(DENTIST, exam, other)
    dentist, first, _ = events(client)
    client.patch(f"/api/calendar/events/{dentist['id']}", json={"day": "2027-01-20"})
    client.delete(f"/api/calendar/events/{first['id']}")

    evaluate(DENTIST, exam, replace(other, place="Raum B 204"), upload_id=upload_id)

    found = [(e["title"], e["day"], e["place"]) for e in events(client)]
    assert found == [
        ("Zahnarzt: Vorsorge", "2027-01-20", "Marktplatz 3"),
        ("Prüfung Programmieren", "2027-02-08", "Raum B 204"),
    ]


# ------------------------------------------------------------------ Export


def _entries(response):
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/calendar")
    calendar = Calendar.from_ical(response.content)
    return {str(entry["summary"]): entry for entry in calendar.walk("VEVENT")}


def test_download_enthaelt_termine_und_offene_aufgaben(client):
    client.post("/api/tasks", json={"description": "Rechnung, bitte; zahlen", "due_date": "2027-01-15"})
    client.post("/api/tasks", json={"description": "Ohne Datum"})
    done = client.post("/api/tasks", json={"description": "Erledigt", "due_date": "2027-01-15"}).json()
    client.patch(f"/api/tasks/{done['id']}", json={"status": "erledigt"})
    create(client, start="09:00", end="15:00")
    # Sommerzeit: Die Uhrzeit bleibt Ortszeit
    create(client, title="Sommer", day="2027-07-01", start="10:00")

    response = client.get("/api/calendar/export.ics")

    entries = _entries(response)
    assert set(entries) == {"Rechnung, bitte; zahlen", "Zoo", "Sommer"}
    task = entries["Rechnung, bitte; zahlen"]
    assert (task["dtstart"].dt, task["dtend"].dt) == (date(2027, 1, 15), date(2027, 1, 16))
    assert entries["Zoo"]["dtstart"].dt == datetime(2027, 2, 2, 9, tzinfo=BERLIN)
    summer = entries["Sommer"]
    assert summer["dtstart"].dt.utcoffset() == timedelta(hours=2)
    assert summer["dtend"].dt - summer["dtstart"].dt == timedelta(hours=1)
    assert b"BEGIN:VTIMEZONE" in response.content
    assert "papermind.ics" in response.headers["content-disposition"]


def test_kennungen_bleiben_bei_jedem_abruf_gleich(client):
    create(client)
    first, second = (_entries(client.get("/api/calendar/export.ics"))["Zoo"]["uid"] for _ in range(2))
    assert first == second


def test_neuer_link_macht_den_alten_ungueltig(client):
    old = client.get("/api/calendar/feed").json()["path"]
    assert client.get("/api/calendar/feed").json()["path"] == old
    create(client)
    assert "Zoo" in _entries(client.get(old))

    new = client.post("/api/calendar/feed/renew").json()["path"]

    assert client.get(old).status_code == 404
    assert "Zoo" in _entries(client.get(new))
    assert client.get("/api/calendar/feed/falsch.ics").status_code == 404


def test_abo_schluessel_steht_nicht_im_zugriffslog(client):
    path = "/api/calendar/feed/geheim-123.ics"
    record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s"', ("127.0.0.1", "GET", path), None)
    assert all(check.filter(record) for check in logging.getLogger("uvicorn.access").filters)
    assert "geheim" not in record.getMessage() and "/calendar/feed/" in record.getMessage()
