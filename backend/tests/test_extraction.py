"""KI-Extraktion: Umrechnen, Belegen im Text, Fehler des Modells, Endpunkte und Einbindung in die Warteschlange."""

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.db.models import ExtractionStatus, ReadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.features.extraction.model import ExtractionInvalidError, ExtractionUnavailableError, LmStudioJsonModel
from app.features.extraction.result import SAFE, UNSURE, extract
from app.features.extraction.service import ExtractionService
from app.features.extraction.text import PageText
from app.features.extraction.values import parse_amount, parse_date
from app.features.reading.reading_queue import ReadingQueue
from app.main import create_app
from tests.conftest import existing_types_payload
from tests.doc_helpers import FakeReader, make_letter
from tests.test_search_service import FakeEmbedder

LETTER = "Jobcenter Musterstadt. Bescheid vom 08.02.2023. Bewilligt werden 1.234,56 EUR monatlich."


class FakeJsonModel:
    """Antwortet je Aufruf mit dem nächsten Eintrag (dict oder Ausnahme)."""

    model_name = "unecht"

    def __init__(self, *answers):
        self.answers = list(answers)
        self.appointments: list[dict] = []
        self.calls: list[str] = []

    def complete_json(self, system, user, schema, max_tokens):
        if list(schema["properties"]) == ["termine"]:
            return {"termine": self.appointments}
        self.calls.append(user)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def fields_answer(**overrides):
    answer = {
        "titel": "Bürgergeld-Bescheid",
        "absender": "Jobcenter Musterstadt",
        "empfaenger": None,
        "dokumentdatum": "08.02.2023",
        "betreff": None,
        "aktenzeichen_oder_kundennummer": "00000000000",
        "gesamtbetrag": "1.234,56 EUR",
        "zusammenfassung": "Bewilligung.",
        "zeitraum_von": None,
        "zeitraum_bis": None,
        "widerspruchsfrist": None,
        "betraege": [],
        "fristen": [
            {"beschreibung": "Widerspruch", "art": "relativ", "datum": None, "regel": "innerhalb eines Monats"}
        ],
    }
    return {**answer, **overrides}


def test_betraege_und_daten_werden_im_code_umgerechnet():
    assert parse_amount("1.234,56 EUR") == 1234.56
    assert parse_amount("$1,234.50") == 1234.5
    assert parse_amount("90.39") == 90.39
    assert parse_amount("1.234") == 1234
    assert parse_amount("kein Betrag") is None
    assert parse_date("08.02.2023").isoformat() == "2023-02-08"
    assert parse_date("8. Februar 2023").isoformat() == "2023-02-08"
    assert parse_date("26-Mar-2009").isoformat() == "2009-03-26"
    assert parse_date("31.02.2023") is None


def test_konfidenz_nach_regel_erfundene_nummer_ist_unsicher():
    model = FakeJsonModel({"typ": "Behördenbescheid"}, fields_answer())
    result = extract([PageText(1, LETTER)], model)
    by_key = {f.key: f for f in result.fields}
    assert result.doc_type == "Behördenbescheid"
    assert by_key["absender"].konfidenz == SAFE and by_key["absender"].quelle == "Seite 1"
    assert by_key["dokumentdatum"].wert == "2023-02-08" and by_key["dokumentdatum"].konfidenz == SAFE
    assert by_key["gesamtbetrag"].wert == "1234.56" and by_key["gesamtbetrag"].konfidenz == SAFE
    # Steht nicht im Text: wird nicht verworfen, aber als unsicher markiert
    assert by_key["aktenzeichen_oder_kundennummer"].konfidenz == UNSURE
    assert by_key["empfaenger"].wert is None and by_key["empfaenger"].konfidenz == 0
    # Regel steht nicht wörtlich im Text: berechnet, aber unsicher
    assert result.deadlines[0].art == "relativ" and result.deadlines[0].faellig_am == "2023-03-08"
    assert result.deadlines[0].konfidenz == UNSURE
    # Der Typ bestimmt die Zusatzfelder (Bescheid: Zeitraum, Widerspruchsfrist)
    assert "zeitraum_von" in by_key and "rechnungsnummer" not in by_key


def test_unbekannter_typ_ist_fehler():
    with pytest.raises(ExtractionInvalidError):
        extract([PageText(1, LETTER)], FakeJsonModel({"typ": "Liebesbrief"}))


def test_langer_text_wird_gekuerzt_und_vermerkt():
    model = FakeJsonModel({"typ": "Sonstiges"}, fields_answer())
    result = extract([PageText(1, LETTER * 100)], model, max_chars=2000)
    assert result.truncated is True
    assert len(model.calls[1]) < 2200


@respx.mock
def test_lmstudio_kaputtes_json_und_verbindungsfehler():
    url = "http://lm.test/v1/chat/completions"
    model = LmStudioJsonModel("http://lm.test", "m")
    respx.post(url).respond(200, json={"choices": [{"message": {"content": '{"typ": "Rech'}}]})
    with pytest.raises(ExtractionInvalidError):
        model.complete_json("s", "u", {}, 10)
    respx.post(url).mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(ExtractionUnavailableError):
        model.complete_json("s", "u", {}, 10)


@pytest.fixture
def make_client(settings, paperless_mock):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())

    def build(model):
        return TestClient(create_app(settings, embedder=FakeEmbedder(), extraction_model=model))

    return build


def _upload(client, chosen_type="Behördenbescheid", read=True):
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).create(filename="bescheid.pdf", chosen_type=chosen_type)
    if read:
        client.app.state.search_service.index_document(upload.id, make_letter(heading="Bescheid", paragraph=LETTER))
    return upload.id


def test_endpunkt_extract_und_get(make_client):
    with make_client(FakeJsonModel({"typ": "Steuer"}, fields_answer())) as client:
        upload_id = _upload(client)
        assert client.get(f"/api/uploads/{upload_id}/extraction").status_code == 404
        response = client.post(f"/api/uploads/{upload_id}/extract")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "fertig"
        assert body["ai_type"] == "Steuer" and body["chosen_type"] == "Behördenbescheid"
        assert body["type_matches"] is False
        assert {f["key"] for f in body["fields"]} >= {"absender", "dokumentdatum", "gesamtbetrag"}
        assert client.get(f"/api/uploads/{upload_id}/extraction").json()["ai_type"] == "Steuer"


def test_endpunkt_fehlerfaelle(make_client):
    with make_client(FakeJsonModel(ExtractionUnavailableError("LM Studio aus"))) as client:
        assert client.post("/api/uploads/999/extract").status_code == 404
        unread = _upload(client, read=False)
        response = client.post(f"/api/uploads/{unread}/extract")
        assert response.status_code == 409
        upload_id = _upload(client)
        response = client.post(f"/api/uploads/{upload_id}/extract")
        assert response.status_code == 503
        assert response.json()["code"] == "extraction_unavailable"
        stored = client.get(f"/api/uploads/{upload_id}/extraction").json()
        assert stored["status"] == "fehler" and stored["error"] == "LM Studio aus"


def test_warteschlange_bleibt_durchsuchbar_wenn_extraktion_scheitert(parts):
    factory, search, inbox = parts
    extractor = ExtractionService(factory, FakeJsonModel(ExtractionInvalidError("kaputt")))
    reading = ReadingQueue(factory, FakeReader(), search, inbox, extractor)
    reading.store(1, "brief.pdf", b"%PDF")
    reading.enqueue(1)
    reading.process(1)
    with factory() as session:
        assert ReadStateRepository(session).get(1).status == ReadStatus.DONE
        row = ExtractionRepository(session).get(1)
        assert row.status == ExtractionStatus.FAILED and row.error_text == "kaputt"


def test_fristen_rechnet_der_code():
    from datetime import date

    from app.features.extraction.deadlines import compute_deadline

    # Bescheid Montag 16.09.2024: Bekanntgabe +3 Tage = 19.09., + 1 Monat = 19.10. (Samstag) → Montag 21.10.
    assert compute_deadline("innerhalb eines Monats nach Bekanntgabe", date(2024, 9, 16))[0] == date(2024, 10, 21)
    # Ab 2025 vier Tage bis zur Bekanntgabe: 10.01.2025 + 4 = 14.01., + 1 Monat = 14.02.2025 (Freitag)
    assert compute_deadline("einen Monat nach Bekanntgabe", date(2025, 1, 10))[0] == date(2025, 2, 14)
    assert compute_deadline("14 Tage nach Erhalt", date(2026, 11, 10))[0] == date(2026, 11, 24)
    assert compute_deadline("bald", date(2026, 1, 1))[0] is None
    # Monatsende: 31.01. + 1 Monat = 28.02. (Samstag 2026) → Montag 02.03.
    assert compute_deadline("1 Monat", date(2026, 1, 31))[0] == date(2026, 3, 2)


def test_relative_frist_wird_ab_dokumentdatum_berechnet_und_ist_nie_sicher():
    model = FakeJsonModel(
        {"typ": "Behördenbescheid"},
        fields_answer(
            fristen=[
                {
                    "beschreibung": "Widerspruch",
                    "art": "relativ",
                    "datum": None,
                    "regel": "innerhalb eines Monats nach Bekanntgabe",
                }
            ]
        ),
    )
    deadline = extract([PageText(1, LETTER)], model).deadlines[0]
    # 08.02.2023 + 3 Tage = 11.02., + 1 Monat = 11.03.2023 (Samstag) → 13.03.2023
    assert deadline.faellig_am == "2023-03-13"
    assert deadline.konfidenz < 0.85 and "Bekanntgabe" in deadline.berechnung


def test_review_liste_zeigt_was_zu_entscheiden_ist(make_client):
    with make_client(FakeJsonModel({"typ": "Behördenbescheid"}, fields_answer())) as client:
        assert client.get("/api/review").json() == []
        upload_id = _upload(client)
        client.post(f"/api/uploads/{upload_id}/extract")
        items = client.get("/api/review").json()
        assert len(items) == 1
        item = items[0]
        assert item["upload_id"] == upload_id and item["title"] == "Bürgergeld-Bescheid"
        # Kein Empfänger im Brief: Die Person fehlt
        assert item["person"]["status"] == "ohne_angabe"
        assert item["fields"][0]["key"] == "typ" and item["fields"][0]["confidence"] == 0.95
        [task] = client.get("/api/tasks", params={"upload_id": upload_id}).json()
        assert task["needs_review"] is True and task["source"] == "ki"


# ------------------------------------------------------------------ Auswertestand in der Upload-Anzeige


def test_upload_zeigt_auswertestand(make_client):
    with make_client(FakeJsonModel({"typ": "Steuer"}, fields_answer())) as client:
        upload_id = _upload(client)
        assert client.get(f"/api/uploads/{upload_id}").json()["extract_status"] is None
        client.post(f"/api/uploads/{upload_id}/extract")
        body = client.get(f"/api/uploads/{upload_id}").json()
        assert body["extract_status"] == "fertig" and body["extract_error"] is None
        assert body["extract_seconds"] is not None


def test_auswertung_steht_auf_laeuft_bevor_lesen_fertig_meldet(parts, monkeypatch):
    """Sonst sieht die Oberfläche kurz „gelesen, keine Auswertung“ und hört auf nachzufragen."""
    factory, search, inbox = parts
    seen = []
    original = ReadStateRepository.set

    def spy(self, upload_id, status, **fields):
        if status == ReadStatus.DONE:
            row = ExtractionRepository(self._session).get(upload_id)
            seen.append(row.status if row else None)
        return original(self, upload_id, status, **fields)

    monkeypatch.setattr(ReadStateRepository, "set", spy)
    extractor = ExtractionService(factory, FakeJsonModel({"typ": "Steuer"}, fields_answer()))
    reading = ReadingQueue(factory, FakeReader(), search, inbox, extractor)
    reading.store(1, "brief.pdf", b"%PDF")
    reading.process(1)
    assert seen == [ExtractionStatus.RUNNING]
    with factory() as session:
        assert ExtractionRepository(session).get(1).status == ExtractionStatus.DONE


def test_unerwarteter_fehler_der_auswertung_haengt_nicht_auf_laeuft(parts):
    factory, search, inbox = parts
    extractor = ExtractionService(factory, FakeJsonModel(RuntimeError("Verbindung weg")))
    reading = ReadingQueue(factory, FakeReader(), search, inbox, extractor)
    reading.store(1, "brief.pdf", b"%PDF")
    reading.process(1)
    with factory() as session:
        assert ReadStateRepository(session).get(1).status == ReadStatus.DONE
        row = ExtractionRepository(session).get(1)
        assert row.status == ExtractionStatus.FAILED and "Verbindung weg" in row.error_text


def test_neustart_markiert_laufende_auswertung_als_unterbrochen(parts):
    factory, search, inbox = parts
    with factory() as session:
        ExtractionRepository(session).set(3, ExtractionStatus.RUNNING)
        ExtractionRepository(session).set(4, ExtractionStatus.DONE)
    reading = ReadingQueue(factory, FakeReader(), search, inbox)
    reading.start()
    reading.stop()
    with factory() as session:
        repo = ExtractionRepository(session)
        assert repo.get(3).status == ExtractionStatus.FAILED and "neu gestartet" in repo.get(3).error_text
        assert repo.get(4).status == ExtractionStatus.DONE


def test_unerwarteter_fehler_beim_nachholen_haengt_nicht_auf_laeuft(make_client):
    with make_client(FakeJsonModel(RuntimeError("Verbindung weg"))) as client:
        upload_id = _upload(client)
        with pytest.raises(RuntimeError):
            client.post(f"/api/uploads/{upload_id}/extract")
        body = client.get(f"/api/uploads/{upload_id}").json()
        assert body["extract_status"] == "fehler" and "Verbindung weg" in body["extract_error"]
