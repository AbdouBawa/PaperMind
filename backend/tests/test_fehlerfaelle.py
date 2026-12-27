"""Fehlerfälle rund um KI und Hintergrundarbeit: abgelehnter Import, Modelle ohne Netz, Beenden, deutsche Meldungen."""

import sys
import time
import types

import pytest
from fastapi.testclient import TestClient

from app.db.models import ExtractionStatus, ReadStatus, UploadStatus
from app.db.repositories.chunks import ChunkRepository
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.errors import ModelUnavailableError
from app.features.reading.reading_queue import IMPORT_FAILED_TEXT, ReadingQueue
from app.features.search.reranking import CrossEncoderReranker
from app.features.search.service import SearchService
from app.main import create_app
from tests.conftest import existing_types_payload
from tests.doc_helpers import FakeReader, make_letter
from tests.test_search_service import FakeEmbedder, FakeReranker
from tests.test_uploads import mock_post_document, mock_task, post_upload

# ------------------------------------------------------------------ Paperless lehnt den Import ab (z. B. Duplikat)


def _failed_upload(factory) -> int:
    with factory() as session:
        repo = UploadRepository(session)
        upload = repo.create(filename="brief.pdf", chosen_type="Rechnung")
        upload.status = UploadStatus.FAILED.value
        repo.save(upload)
        return upload.id


def test_abgelehnter_import_wird_nicht_gelesen(parts):
    factory, search, inbox = parts
    upload_id = _failed_upload(factory)
    reader = FakeReader()
    queue = ReadingQueue(factory, reader, search, inbox)
    queue.store(upload_id, "brief.pdf", b"%PDF")
    queue.process(upload_id)
    assert reader.calls == []
    with factory() as session:
        state = ReadStateRepository(session).get(upload_id)
        assert state.status == ReadStatus.FAILED and state.error_text == IMPORT_FAILED_TEXT
    assert search.search("Widerspruch") == []


def test_ablehnung_waehrend_des_lesens_verhindert_das_indexieren(parts):
    factory, search, inbox = parts
    with factory() as session:
        upload_id = UploadRepository(session).create(filename="brief.pdf", chosen_type="Rechnung").id

    class RejectingReader(FakeReader):
        """Paperless meldet das Duplikat, während das Lesemodell noch arbeitet."""

        def read(self, content, filename):
            with factory() as session:
                repo = UploadRepository(session)
                upload = repo.get(upload_id)
                upload.status = UploadStatus.FAILED.value
                repo.save(upload)
            return super().read(content, filename)

    queue = ReadingQueue(factory, RejectingReader(), search, inbox)
    queue.store(upload_id, "brief.pdf", b"%PDF")
    queue.process(upload_id)
    assert search.search("Widerspruch") == []
    with factory() as session:
        assert ReadStateRepository(session).get(upload_id).status == ReadStatus.FAILED


def test_nachtraeglich_abgelehnter_import_verschwindet_aus_suche_und_pruefen(settings, paperless_mock):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    mock_post_document(paperless_mock)
    mock_task(paperless_mock, status="FAILURE", result_data={"error_message": "Duplikat von Dokument 3"})
    with TestClient(create_app(settings, embedder=FakeEmbedder())) as client:
        upload_id = post_upload(client).json()["id"]
        # Das Lesen war schneller als Paperless: Abschnitte und Auswertung existieren schon
        client.app.state.search_service.index_document(upload_id, make_letter(heading="Brief", paragraph="Widerspruch"))
        with client.app.state.session_factory() as session:
            ReadStateRepository(session).set(upload_id, ReadStatus.DONE)
            ExtractionRepository(session).set(upload_id, ExtractionStatus.DONE, result_json="{}")

        body = client.get(f"/api/uploads/{upload_id}").json()
        assert body["status"] == "fehler" and "Duplikat" in body["error_text"]
        assert body["read_status"] == "fehler" and body["extract_status"] is None
        with client.app.state.session_factory() as session:
            assert ChunkRepository(session).for_upload(upload_id) == []
        assert client.get("/api/review").json() == []
        response = client.post(f"/api/uploads/{upload_id}/read")
        assert response.status_code in (422, 400)


# ------------------------------------------------------------------ Modelle ohne Netz


def test_reranker_ohne_netz_meldet_deutsch_und_versucht_nicht_bei_jeder_suche(monkeypatch):
    calls = []

    def broken_cross_encoder(*args, **kwargs):
        calls.append(args)
        raise OSError("We couldn't connect to 'https://huggingface.co'")

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(CrossEncoder=broken_cross_encoder))
    reranker = CrossEncoderReranker("BAAI/bge-reranker-v2-m3")
    for _ in range(2):
        with pytest.raises(ModelUnavailableError) as error:
            reranker.score("Frage", ["Text"])
        assert "ließ sich nicht laden" in error.value.detail
    assert len(calls) == 1


def test_suche_laeuft_ohne_reranker_weiter(engine, embedder):
    class BrokenReranker(FakeReranker):
        def score(self, query, texts):
            raise ModelUnavailableError("Reranker fehlt")

    service = SearchService(create_session_factory(engine), embedder, BrokenReranker("x"))
    service.index_document(1, make_letter(heading="Heizkosten", paragraph="Die Heizkosten werden monatlich gezahlt."))
    hits = service.search("Heizkosten")
    assert hits and hits[0].upload_id == 1


@pytest.fixture
def engine():
    engine = create_db_engine("sqlite://")
    init_db(engine)
    return engine


@pytest.fixture
def embedder():
    return FakeEmbedder()


def test_suchmodell_ohne_netz_gibt_503_mit_deutscher_meldung(search_client):
    class BrokenEmbedder(FakeEmbedder):
        def embed(self, texts):
            raise ModelUnavailableError("Das Suchmodell ließ sich nicht laden.")

    search_client.app.state.search_service._embedder = BrokenEmbedder()
    response = search_client.get("/api/search", params={"q": "Heizkosten"})
    assert response.status_code == 503
    assert response.json()["code"] == "model_unavailable"


# ------------------------------------------------------------------ Beenden


def test_stop_wartet_auf_den_thread_und_laesst_wartende_auftraege_liegen(parts):
    factory, search, inbox = parts

    class SlowReader(FakeReader):
        def read(self, content, filename):
            time.sleep(0.3)
            return super().read(content, filename)

    reader = SlowReader()
    queue = ReadingQueue(factory, reader, search, inbox)
    for upload_id in (1, 2, 3):
        queue.store(upload_id, "brief.pdf", b"%PDF")
        queue.enqueue(upload_id)
    queue.start()
    time.sleep(0.1)  # Auftrag 1 läuft
    started = time.perf_counter()
    queue.stop(timeout=5)
    assert time.perf_counter() - started < 2  # wartet nicht, bis alle drei gelesen sind
    assert not queue._thread.is_alive()
    with factory() as session:
        states = ReadStateRepository(session)
        assert states.get(1).status == ReadStatus.DONE
        assert states.get(3).status == ReadStatus.WAITING  # kommt beim nächsten Start neu dran


# ------------------------------------------------------------------ Deutsche Meldungen statt „Not Found“


def test_unbekannte_adresse_und_methode_melden_deutsch(client):
    response = client.get("/api/gibt-es-nicht")
    assert response.status_code == 404
    assert response.json() == {"detail": response.json()["detail"], "code": "not_found"}
    assert "gibt es im Backend nicht" in response.json()["detail"]
    response = client.delete("/api/review")
    assert response.status_code == 405 and "nicht erlaubt" in response.json()["detail"]


def test_unerwarteter_fehler_kommt_als_json(settings, paperless_mock):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    app = create_app(settings)

    @app.get("/api/kaputt")
    def broken():
        raise RuntimeError("geheim")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/kaputt")
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert "geheim" not in response.json()["detail"]


# ------------------------------------------------------------------ Funde der Durchsicht


def test_fristen_mit_anderem_bezug_bekommen_kein_falsches_datum():
    from datetime import date

    from app.features.extraction.deadlines import compute_deadline

    for rule in ("spätestens 3 Monate vor Vertragsende kündigen", "zum Quartalsende", "einen Monat vor Ablauf"):
        assert compute_deadline(rule, date(2026, 1, 15))[0] is None, rule
    assert compute_deadline("innerhalb eines Monats nach Bekanntgabe", date(2026, 1, 15))[0] is not None
    # Kernfall bei Bescheiden: „vor dem Sozialgericht“ darf die Berechnung nicht verhindern
    rule = "innerhalb eines Monats nach Bekanntgabe Klage vor dem Sozialgericht erheben"
    assert compute_deadline(rule, date(2026, 1, 15))[0] is not None


def test_ablehnung_waehrend_der_auswertung_verwirft_das_ergebnis(parts):
    from app.features.extraction.service import ExtractionService
    from tests.test_extraction import FakeJsonModel, fields_answer

    factory, search, inbox = parts
    with factory() as session:
        upload_id = UploadRepository(session).create(filename="brief.pdf", chosen_type="Rechnung").id
    search.index_document(upload_id, make_letter(heading="Brief", paragraph="Rechnung vom 08.02.2023"))

    class RejectingModel(FakeJsonModel):
        def complete_json(self, system, user, schema, max_tokens):
            with factory() as session:
                repo = UploadRepository(session)
                upload = repo.get(upload_id)
                upload.status = UploadStatus.FAILED.value
                repo.save(upload)
            return super().complete_json(system, user, schema, max_tokens)

    service = ExtractionService(factory, RejectingModel({"typ": "Rechnung"}, fields_answer()))
    assert service.run(upload_id) is None
    with factory() as session:
        assert ExtractionRepository(session).get(upload_id) is None


def test_pruefliste_ueberspringt_abgelehnte_uploads(search_client):
    with search_client.app.state.session_factory() as session:
        repo = UploadRepository(session)
        upload = repo.create(filename="brief.pdf", chosen_type="Rechnung")
        upload.status = UploadStatus.FAILED.value
        repo.save(upload)
        ExtractionRepository(session).set(upload.id, ExtractionStatus.DONE, result_json="{}")
    assert search_client.get("/api/review").json() == []
