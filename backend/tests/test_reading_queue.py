"""Lesen nach dem Upload: Warteschlange, Lesestand und Anzeige im Upload."""

import time

import pytest
from fastapi.testclient import TestClient

from app.db.models import ReadStatus
from app.db.repositories import ReadStateRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.main import create_app
from app.services.reading_queue import ReadingQueue
from app.services.search import SearchService
from tests.conftest import existing_types_payload
from tests.doc_helpers import make_letter
from tests.test_search_service import FakeEmbedder
from tests.test_uploads import mock_post_document, mock_task, post_upload


class FakeReader:
    def __init__(self, error: Exception | None = None, empty: bool = False):
        self.error = error
        self.empty = empty
        self.calls: list[str] = []

    def read(self, content: bytes, filename: str):
        self.calls.append(filename)
        if self.error:
            raise self.error
        if self.empty:
            from docling_core.types.doc import DoclingDocument

            return DoclingDocument(name="leer"), 1
        return make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen."), 1


@pytest.fixture
def parts(tmp_path):
    engine = create_db_engine("sqlite://")
    init_db(engine)
    factory = create_session_factory(engine)
    search = SearchService(factory, FakeEmbedder())
    return factory, search, tmp_path


def _state(factory, upload_id):
    with factory() as session:
        return ReadStateRepository(session).get(upload_id)


def test_lesen_macht_durchsuchbar(parts):
    factory, search, inbox = parts
    queue = ReadingQueue(factory, FakeReader(), search, inbox)
    queue.store(7, "brief.pdf", b"%PDF-1.4")
    queue.enqueue(7)
    assert _state(factory, 7).status == ReadStatus.WAITING.value
    queue.process(7)
    state = _state(factory, 7)
    assert state.status == ReadStatus.DONE.value
    assert state.pages == 1 and state.chunks >= 1 and state.error_text is None
    assert search.search("Widerspruch")[0].upload_id == 7


def test_fehler_beim_lesen_landet_im_lesestand(parts):
    factory, search, inbox = parts
    queue = ReadingQueue(factory, FakeReader(error=RuntimeError("LM Studio aus")), search, inbox)
    queue.store(3, "brief.pdf", b"%PDF-1.4")
    queue.enqueue(3)
    queue.process(3)
    state = _state(factory, 3)
    assert state.status == ReadStatus.FAILED.value
    assert "LM Studio aus" in state.error_text
    assert search.search("Widerspruch") == []


def test_fehlende_datei_im_eingang(parts):
    factory, search, inbox = parts
    queue = ReadingQueue(factory, FakeReader(), search, inbox)
    queue.enqueue(4)
    queue.process(4)
    assert _state(factory, 4).status == ReadStatus.FAILED.value


def test_neustart_reiht_unfertiges_neu_ein(parts):
    factory, search, inbox = parts
    with factory() as session:
        ReadStateRepository(session).set(5, ReadStatus.READING)
        ReadStateRepository(session).set(6, ReadStatus.DONE)
    reader = FakeReader()
    queue = ReadingQueue(factory, reader, search, inbox)
    queue.store(5, "brief.pdf", b"%PDF-1.4")
    queue.start()
    try:
        for _ in range(100):
            if _state(factory, 5).status == ReadStatus.DONE.value:
                break
            time.sleep(0.05)
    finally:
        queue.stop()
    assert _state(factory, 5).status == ReadStatus.DONE.value
    assert reader.calls == ["brief.pdf"]


def test_upload_wird_gelesen_und_zeigt_lesestand(settings, paperless_mock, tmp_path):
    settings.read_after_upload = True
    settings.inbox_dir = tmp_path
    # Datei statt Arbeitsspeicher: Dort teilen sich alle Threads eine Verbindung, Lese-Thread und Anfrage stören sich
    settings.database_url = f"sqlite:///{tmp_path / 'test.db'}"
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    mock_post_document(paperless_mock)
    mock_task(paperless_mock, status="STARTED")
    with TestClient(create_app(settings, embedder=FakeEmbedder(), reader=FakeReader())) as client:
        created = post_upload(client)
        assert created.status_code == 201
        assert created.json()["read_status"] in ("wartet", "liest", "fertig")
        upload_id = created.json()["id"]
        assert (tmp_path / str(upload_id) / "rechnung.pdf").exists()
        body = {}
        for _ in range(100):
            body = client.get(f"/api/uploads/{upload_id}").json()
            if body["read_status"] == "fertig":
                break
            time.sleep(0.05)
        assert body["read_status"] == "fertig"
        assert body["read_pages"] == 1
        hits = client.get("/api/search", params={"q": "Widerspruch"}).json()["hits"]
        assert hits[0]["upload_id"] == upload_id
        assert hits[0]["filename"] == "rechnung.pdf"


def test_upload_ohne_lesen_hat_keinen_lesestand(client, paperless_mock):
    mock_post_document(paperless_mock)
    assert post_upload(client).json()["read_status"] is None


def test_leeres_dokument_gilt_als_fehler(parts):
    factory, search, inbox = parts
    queue = ReadingQueue(factory, FakeReader(empty=True), search, inbox)
    queue.store(8, "leer.pdf", b"%PDF-1.4")
    queue.enqueue(8)
    queue.process(8)
    state = _state(factory, 8)
    assert state.status == ReadStatus.FAILED.value
    assert state.error_text == "Kein Text erkannt."


def test_thread_ueberlebt_fehler_ausserhalb_des_lesens(parts, monkeypatch):
    factory, search, inbox = parts
    queue = ReadingQueue(factory, FakeReader(), search, inbox)
    calls = []
    original = queue.process

    def flaky(upload_id):
        calls.append(upload_id)
        if upload_id == 1:
            raise RuntimeError("database is locked")
        original(upload_id)

    monkeypatch.setattr(queue, "process", flaky)
    queue.store(2, "brief.pdf", b"%PDF-1.4")
    queue.start()
    try:
        queue.enqueue(1)
        queue.enqueue(2)
        for _ in range(100):
            if (state := _state(factory, 2)) and state.status == ReadStatus.DONE.value:
                break
            time.sleep(0.05)
    finally:
        queue.stop()
    assert calls == [1, 2]
    assert _state(factory, 2).status == ReadStatus.DONE.value


def test_aelterer_upload_wird_aus_paperless_nachgelesen(settings, paperless_mock, tmp_path):
    settings.read_after_upload = True
    settings.inbox_dir = tmp_path / "eingang"
    settings.database_url = f"sqlite:///{tmp_path / 'test.db'}"
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    download = paperless_mock.get("/api/documents/42/download/").respond(200, content=b"%PDF-1.4 alt")
    with TestClient(create_app(settings, embedder=FakeEmbedder(), reader=FakeReader())) as client:
        with client.app.state.session_factory() as session:
            from app.db.repositories import UploadRepository

            repo = UploadRepository(session)
            upload = repo.create(filename="alt.pdf", chosen_type="Rechnung")
            upload.status = "fertig"
            upload.paperless_doc_id = 42
            repo.save(upload)
            upload_id = upload.id
        response = client.post(f"/api/uploads/{upload_id}/read")
        assert response.status_code == 200
        assert download.called
        assert download.calls[0].request.url.params["original"] == "true"
        for _ in range(100):
            if client.get(f"/api/uploads/{upload_id}").json()["read_status"] == "fertig":
                break
            time.sleep(0.05)
        assert client.get(f"/api/uploads/{upload_id}").json()["read_status"] == "fertig"


def test_nachlesen_unbekannter_upload_und_ausgeschaltet(client):
    assert client.post("/api/uploads/999/read").status_code == 404


def test_paperless_dokument_ohne_upload_wird_gelesen_ohne_auswertung(settings, paperless_mock, tmp_path):
    """POST /api/documents/{id}/read: nur lesen aus Paperless (kein Schreiben), Eintrag anlegen, nicht auswerten."""
    from tests.test_extraction import FakeJsonModel

    settings.read_after_upload = True
    settings.inbox_dir = tmp_path / "eingang"
    settings.database_url = f"sqlite:///{tmp_path / 'test.db'}"
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    paperless_mock.get("/api/documents/3/").respond(200, json={"id": 3, "title": "Muster", "document_type": None,
                                                                "original_file_name": "muster.pdf"})
    download = paperless_mock.get("/api/documents/3/download/").respond(200, content=b"%PDF-1.4 muster")
    json_model = FakeJsonModel()
    app = create_app(settings, embedder=FakeEmbedder(), reader=FakeReader(), extraction_model=json_model)
    with TestClient(app) as client:
        response = client.post("/api/documents/3/read")
        assert response.status_code == 200
        body = response.json()
        assert body["paperless_doc_id"] == 3 and body["filename"] == "muster.pdf" and body["status"] == "fertig"
        upload_id = body["id"]
        for _ in range(100):
            if client.get(f"/api/uploads/{upload_id}").json()["read_status"] == "fertig":
                break
            time.sleep(0.05)
        out = client.get(f"/api/uploads/{upload_id}").json()
        assert out["read_status"] == "fertig"
        assert out["extract_status"] is None  # nicht automatisch ausgewertet
        assert client.get("/api/search", params={"q": "Widerspruch"}).json()["hits"][0]["upload_id"] == upload_id
        # Zweiter Aufruf legt nichts neu an und lädt nicht erneut
        again = client.post("/api/documents/3/read").json()
        assert again["id"] == upload_id
        assert download.call_count == 1
    # Nur lesende Anfragen an Paperless
    assert {call.request.method for call in paperless_mock.calls} == {"GET"}


def test_paperless_dokument_unbekannt_ergibt_404(settings, paperless_mock, tmp_path):
    settings.read_after_upload = True
    settings.inbox_dir = tmp_path / "eingang"
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    paperless_mock.get("/api/documents/999/").respond(404, json={"detail": "Not found."})
    with TestClient(create_app(settings, embedder=FakeEmbedder(), reader=FakeReader())) as client:
        assert client.post("/api/documents/999/read").status_code == 404
