"""Scan-Ordner (F01): annehmen, warten, aussortieren, Neustart, Duplikate und Ausfälle."""

import io
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db.models import ExtractionStatus, ReadStatus, UploadStatus, utc_now
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import PaperlessServerError, PaperlessUnreachableError
from app.features.extraction.model import ExtractionOfflineError
from app.features.extraction.service import ExtractionService
from app.features.reading.reader import ReaderUnavailableError
from app.features.reading.reading_queue import ReadingQueue
from app.features.records.service import Finding, RecordService
from app.features.scan_folder import watcher
from app.features.scan_folder.watcher import folder_problem
from app.features.uploads.file_validation import validate_file
from app.main import create_app
from tests.conftest import existing_types_payload, paginated
from tests.doc_helpers import FakeReader
from tests.test_extraction import FakeJsonModel, fields_answer
from tests.test_uploads import TASK_ID, mock_post_document, mock_task, post_upload


def real_pdf(shade: int = 255) -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.effect_noise((200, 280), shade).convert("RGB").save(buffer, format="PDF")
    return buffer.getvalue()


@pytest.fixture
def scans(tmp_path):
    folder = tmp_path / "scans"
    folder.mkdir()
    return folder


@pytest.fixture
def clock(monkeypatch):
    """Uhr des Scan-Ordners, von Hand weitergestellt."""

    class Clock:
        now = 1000.0

        def monotonic(self):
            return self.now

    fake = Clock()
    monkeypatch.setattr(watcher, "time", fake)
    return fake


@pytest.fixture
def client(settings, paperless_mock, scans):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    settings.scan_folder = str(scans)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def look(client, clock, seconds=5.0):
    """Zwei Durchgänge im Abstand von ``seconds``."""
    client.portal.call(client.app.state.scan_folder.run_once)
    clock.now += seconds
    client.portal.call(client.app.state.scan_folder.run_once)


def names(folder):
    return sorted(path.name for path in folder.iterdir()) if folder.exists() else []


# ------------------------------------------------------------------ Annehmen


def test_datei_wird_angenommen_verschoben_und_ohne_typ_uebergeben(client, clock, scans, paperless_mock):
    route = mock_post_document(paperless_mock)
    (scans / "brief.pdf").write_bytes(real_pdf())
    look(client, clock)
    assert names(scans) == ["erledigt"] and names(scans / "erledigt") == ["brief.pdf"]

    client.portal.call(client.app.state.handover.flush)
    mock_task(paperless_mock, status="success", related_document_ids=[42])
    client.portal.call(client.app.state.handover.follow_imports)
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).get(1)
    # Ohne offene Seite: Der Hintergrundlauf verfolgt den Import selbst
    assert upload.status == "fertig" and upload.paperless_doc_id == 42
    assert upload.chosen_type is None and upload.scan_file is None
    assert b'name="document_type"' not in route.calls.last.request.content


def test_datei_im_kopiervorgang_wird_nicht_halb_gelesen(client, clock, scans):
    content = real_pdf()
    path = scans / "gross.pdf"
    path.write_bytes(content[:-200])
    look(client, clock)
    assert names(scans) == ["gross.pdf"]
    path.write_bytes(content)
    look(client, clock, seconds=1)
    assert names(scans) == ["gross.pdf"]
    look(client, clock)
    assert names(scans / "erledigt") == ["gross.pdf"]
    with client.app.state.session_factory() as session:
        stored = client.app.state.intake._inbox.file(UploadRepository(session).list_recent(5)[0].id)
    assert stored.read_bytes() == content


def test_versteckte_und_temporaere_dateien_und_ordner_bleiben_liegen(client, clock, scans):
    skipped = [".DS_Store", "a.pdf.part", "b.tmp", "c.pdf.crdownload", "~$d.pdf"]
    for name in skipped:
        (scans / name).write_bytes(real_pdf())
    (scans / "unterordner").mkdir()
    look(client, clock, seconds=100)
    assert names(scans) == sorted([*skipped, "unterordner"])
    assert client.get("/api/scans").json()["pending"] == 0


# ------------------------------------------------------------------ Fehler


@pytest.mark.parametrize(
    ("name", "content", "reason"),
    [
        ("notiz.txt", b"nur Text", "nicht unterstütztes Format"),
        ("kaputt.pdf", b"%PDF-1.4 Unsinn", "beschädigt"),
        ("halb.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 20, "beschädigt oder unvollständig"),
        ("leer.pdf", b"", "ist leer"),
        ("riesig.pdf", b"%PDF-1.4" + b"0" * 1024 * 1024, "größer als die erlaubten 1 MB"),
    ],
)
def test_unbrauchbares_wandert_erst_nach_einer_weile_nach_fehler(client, clock, scans, name, content, reason):
    (scans / name).write_bytes(content)
    look(client, clock)
    assert names(scans) == [name]
    look(client, clock, seconds=40)
    assert names(scans / "fehler") == [name]
    (notice,) = client.get("/api/scans").json()["notices"]
    assert notice["kind"] == "fehler" and notice["filename"] == name and reason in notice["text"]
    assert client.get("/api/uploads").json() == []


def test_unlesbare_datei_haelt_die_anderen_nicht_auf(client, clock, scans):
    (scans / "a.pdf").write_bytes(real_pdf())
    (scans / "a.pdf").chmod(0)
    (scans / "b.pdf").write_bytes(real_pdf())
    look(client, clock)
    assert names(scans / "fehler") == ["a.pdf"] and names(scans / "erledigt") == ["b.pdf"]


def test_erneut_versuchen_legt_die_datei_zurueck(client, clock, scans):
    (scans / "kaputt.pdf").write_bytes(b"%PDF-1.4 Unsinn")
    look(client, clock, seconds=40)
    notice_id = client.get("/api/scans").json()["notices"][0]["id"]
    body = client.post(f"/api/scans/{notice_id}/retry").json()
    assert body["notices"] == [] and body["pending"] == 1
    assert (scans / "kaputt.pdf").exists() and names(scans / "fehler") == []
    assert client.post(f"/api/scans/{notice_id}/retry").status_code == 404


def test_gleicher_name_ueberschreibt_nichts(client, clock, scans):
    for text in (b"eins", b"zwei"):
        (scans / "scan.txt").write_bytes(text)
        look(client, clock, seconds=40)
    assert names(scans / "fehler") == ["scan (2).txt", "scan.txt"]
    assert (scans / "fehler" / "scan.txt").read_bytes() == b"eins"
    assert len(client.get("/api/scans").json()["notices"]) == 2


# ------------------------------------------------------------------ Einstellung


def test_ohne_einstellung_ist_die_ueberwachung_aus(settings, paperless_mock):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    assert Settings(_env_file=None, scan_folder="  ").scan_folder == ""
    with TestClient(create_app(settings)) as test_client:
        test_client.portal.call(test_client.app.state.scan_folder.run_once)
        body = test_client.get("/api/scans").json()
    assert body == {"enabled": False, "problem": None, "pending": 0, "notices": []}


def test_unbrauchbarer_ordner_wird_mit_grund_abgelehnt(tmp_path):
    consume = tmp_path / "Consume"
    consume.mkdir()
    assert "consume-Ordner" in folder_problem(consume)
    assert "gibt es nicht" in folder_problem(tmp_path / "fehlt")
    assert "vollständiger Pfad" in folder_problem(tmp_path.relative_to(tmp_path.anchor))
    assert folder_problem(tmp_path) is None


def test_fehlender_ordner_steht_in_der_uebersicht(client, clock, scans):
    scans.rmdir()
    look(client, clock)
    assert "gibt es nicht" in client.get("/api/scans").json()["problem"]


# ------------------------------------------------------------------ Duplikate


def test_dieselbe_datei_zweimal_ergibt_ein_dokument_und_einen_hinweis(client, clock, scans, paperless_mock):
    mock_post_document(paperless_mock)
    mock_task(paperless_mock)
    content = real_pdf()
    first = post_upload(client, content=content).json()
    (scans / "nochmal.pdf").write_bytes(content)
    look(client, clock)
    assert len(client.get("/api/uploads").json()) == 1
    (notice,) = client.get("/api/scans").json()["notices"]
    assert notice["kind"] == "vorhanden" and notice["paperless_doc_id"] is None
    assert names(scans / "erledigt") == ["nochmal.pdf"]

    response = post_upload(client, content=content)
    assert response.status_code == 200
    assert response.json()["duplicate"] is True and response.json()["id"] == first["id"]


def test_in_paperless_geloeschtes_darf_neu_kommen(client, paperless_mock):
    mock_post_document(paperless_mock)
    mock_task(paperless_mock, status="success", related_document_ids=[42])
    first = post_upload(client).json()["id"]
    client.get(f"/api/uploads/{first}")
    paperless_mock.get("/api/documents/42/").respond(200, json={"id": 42})
    assert post_upload(client).json()["duplicate"] is True
    paperless_mock.get("/api/documents/42/").respond(404)
    response = post_upload(client)
    assert response.status_code == 201 and response.json()["id"] != first


# ------------------------------------------------------------------ Neustart


def test_neustart_nach_dem_annehmen_verschiebt_nur_noch(client, clock, scans, monkeypatch):
    (scans / "brief.pdf").write_bytes(real_pdf())
    folder = client.app.state.scan_folder
    with monkeypatch.context() as patch:
        patch.setattr(folder, "_finish_moves", lambda _: None)
        look(client, clock)
    assert names(scans) == ["brief.pdf"]
    look(client, clock)
    assert names(scans / "erledigt") == ["brief.pdf"]
    assert len(client.get("/api/uploads").json()) == 1
    assert client.get("/api/scans").json()["notices"] == []


def test_abbruch_vor_dem_festschreiben_hinterlaesst_keinen_eintrag(client, clock, scans, monkeypatch):
    (scans / "brief.pdf").write_bytes(real_pdf())
    inbox = client.app.state.intake._inbox
    original = inbox.store

    def broken(*args):
        original(*args)
        raise OSError("Platte voll")

    with monkeypatch.context() as patch:
        patch.setattr(inbox, "store", broken)
        look(client, clock)
    assert client.get("/api/uploads").json() == [] and names(scans) == ["brief.pdf"]
    look(client, clock)
    assert len(client.get("/api/uploads").json()) == 1


def test_unterbrochene_auswertung_laeuft_nach_dem_neustart_weiter(parts):
    factory, search, inbox = parts
    extractor = ExtractionService(factory, FakeJsonModel({"typ": "Steuer"}, fields_answer()))
    first = ReadingQueue(factory, FakeReader(), search, inbox)
    first.store(1, "brief.pdf", b"%PDF")
    first.process(1)
    with factory() as session:
        ExtractionRepository(session).set(1, ExtractionStatus.RUNNING)
    second = ReadingQueue(factory, FakeReader(), search, inbox, extractor)
    second.start()
    second.stop()
    # ``stop`` lässt Wartendes liegen, darum den Auftrag hier selbst ausführen
    second.process(1)
    with factory() as session:
        assert ExtractionRepository(session).get(1).status == ExtractionStatus.DONE


# ------------------------------------------------------------------ Paperless aus


def test_paperless_aus_upload_wartet_und_wird_nachgeholt(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").mock(side_effect=httpx.ConnectError("aus"))
    body = post_upload(client).json()
    assert body["status"] == "hochgeladen" and "nicht erreichbar" in body["error_text"]

    paperless_mock.get("/api/tasks/").mock(side_effect=httpx.ConnectError("aus"))
    # Auch was ohne eigenen Versuch wartet (Scan-Ordner), nennt den Grund
    other = client.app.state.intake.accept(validate_file("scan.pdf", real_pdf(), 10**6)).upload_id
    with pytest.raises(PaperlessUnreachableError):
        client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        assert "nicht erreichbar" in UploadRepository(session).get(other).error_text

    # Die Suche nach der früheren Übergabe scheitert: Übergeben wird trotzdem
    mock_post_document(paperless_mock)
    paperless_mock.get("/api/tasks/").respond(400)
    client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).get(body["id"])
    assert upload.status == "wird_verarbeitet" and upload.error_text is None


def test_abgerissene_uebergabe_legt_nichts_doppelt_an(client, paperless_mock):
    post = paperless_mock.post("/api/documents/post_document/").mock(side_effect=httpx.ReadTimeout("langsam"))
    upload_id = post_upload(client).json()["id"]
    task = {"task_id": TASK_ID, "input_data": {"filename": "rechnung.pdf"}}
    paperless_mock.get("/api/tasks/").respond(200, json=paginated([task]))
    client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        assert UploadRepository(session).get(upload_id).paperless_task_id == TASK_ID
    assert post.call_count == 1


@pytest.mark.parametrize("status", [500, 401, 403])
def test_stoerung_in_paperless_laesst_uploads_warten(client, paperless_mock, status):
    """Weder ein Fehler 500 noch ein falscher Token darf Gelesenes und Ausgewertetes verwerfen."""
    paperless_mock.post("/api/documents/post_document/").respond(status)
    body = post_upload(client).json()
    assert body["status"] == "hochgeladen" and body["error_text"]
    paperless_mock.get("/api/tasks/").respond(200, json=paginated([]))
    mock_post_document(paperless_mock)
    client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        assert UploadRepository(session).get(body["id"]).status == "wird_verarbeitet"


def test_dauerhafter_fehler_500_gibt_nach_einer_stunde_auf(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").respond(500)
    paperless_mock.get("/api/tasks/").respond(200, json=paginated([]))
    upload_id = post_upload(client).json()["id"]
    with client.app.state.session_factory() as session:
        UploadRepository(session).get(upload_id).handover_since = utc_now() - timedelta(hours=2)
        session.commit()
    with pytest.raises(PaperlessServerError):
        client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        assert UploadRepository(session).get(upload_id).status == "fehler"


def test_aufgabe_einer_aehnlich_benannten_datei_wird_nicht_uebernommen(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").mock(side_effect=httpx.ReadTimeout("langsam"))
    upload_id = post_upload(client).json()["id"]
    other = {"task_id": "fremd", "input_data": {"filename": "alte-rechnung.pdf"}}
    paperless_mock.get("/api/tasks/").respond(200, json=paginated([other]))
    mock_post_document(paperless_mock)
    client.portal.call(client.app.state.handover.flush)
    with client.app.state.session_factory() as session:
        assert UploadRepository(session).get(upload_id).paperless_task_id == TASK_ID


@pytest.mark.parametrize("name", ["erledigt", "fehler"])
def test_datei_statt_unterordner_wird_gemeldet(tmp_path, name):
    (tmp_path / name).write_text("x")
    assert name in (folder_problem(tmp_path) or "")


def test_gescheiterter_upload_laesst_sich_wiederholen(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").respond(400)
    failed = post_upload(client).json()["upload_id"]
    route = mock_post_document(paperless_mock)
    assert client.post(f"/api/uploads/{failed}/retry").json()["status"] == "hochgeladen"
    client.portal.call(client.app.state.handover.flush)
    assert route.called


def test_wiederholen_legt_nichts_doppelt_an(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").respond(400)
    failed = post_upload(client).json()["upload_id"]
    mock_post_document(paperless_mock)
    # Der gescheiterte Upload ist kein Duplikat, die Datei darf neu kommen
    assert post_upload(client).status_code == 201
    response = client.post(f"/api/uploads/{failed}/retry")
    assert response.status_code == 422 and "schon vorhanden" in response.json()["detail"]
    assert client.post("/api/uploads/999/retry").status_code == 404


# ------------------------------------------------------------------ LM Studio aus


def test_lm_studio_aus_dokument_wartet_und_wird_nachgeholt(parts):
    factory, search, inbox = parts
    reader = FakeReader(error=ReaderUnavailableError("LM Studio antwortet nicht."))
    model = FakeJsonModel(ExtractionOfflineError("LM Studio antwortet nicht."))
    queue = ReadingQueue(factory, reader, search, inbox, ExtractionService(factory, model))
    queue.store(1, "brief.pdf", b"%PDF")
    queue.enqueue(1)

    queue.process(1)
    with factory() as session:
        state = ReadStateRepository(session).get(1)
        assert state.status == ReadStatus.WAITING and "LM Studio" in state.error_text

    reader.error = None
    queue.process(1)
    with factory() as session:
        assert ReadStateRepository(session).get(1).status == ReadStatus.DONE
        assert ExtractionRepository(session).get(1).status == ExtractionStatus.WAITING

    queue._extractor = ExtractionService(factory, FakeJsonModel({"typ": "Steuer"}, fields_answer()))
    queue.process(1)
    with factory() as session:
        assert ExtractionRepository(session).get(1).status == ExtractionStatus.DONE
    # Nur ausgewertet, nicht noch einmal gelesen
    assert len(reader.calls) == 2


def test_wartendes_kommt_im_thread_von_selbst_wieder_dran(parts, tmp_path):
    import time

    from app.db.session import create_db_engine, create_session_factory, init_db

    _, search, inbox = parts
    engine = create_db_engine(f"sqlite:///{tmp_path / 'thread.db'}")
    init_db(engine)
    factory = create_session_factory(engine)
    search._session_factory = factory

    class Flaky(FakeReader):
        def read(self, content, filename):
            self.error = ReaderUnavailableError("aus") if len(self.calls) < 2 else None
            return super().read(content, filename)

    reader = Flaky()
    queue = ReadingQueue(factory, reader, search, inbox, retry_seconds=0.05)
    queue.store(1, "brief.pdf", b"%PDF")
    queue.enqueue(1)
    queue.start()
    try:
        for _ in range(100):
            with factory() as session:
                if ReadStateRepository(session).get(1).status == ReadStatus.DONE:
                    break
            time.sleep(0.05)
    finally:
        queue.stop()
    assert len(reader.calls) == 3


# ------------------------------------------------------------------ Typ ohne Wahl


@pytest.mark.parametrize("write", [False, True])
def test_ohne_wahl_gilt_der_typ_der_ki(client, write):
    findings = [Finding("absender", "Absender", "text", "Stadtwerke", 0.95, "Seite 1")]
    with client.app.state.session_factory() as session:
        uploads = UploadRepository(session)
        upload = uploads.create(filename="a.pdf", chosen_type=None)
        service = RecordService(session)
        service.apply(upload, "Rechnung", findings, write=write)
        field = RecordRepository(session).field(upload.id, "typ")
        assert (field.value, field.source, field.open, field.mirrored) == ("Rechnung", "ki", False, write)

        # Der Mensch entscheidet anders: Eine neue Auswertung ändert das nicht mehr
        service.decide(upload.id, "typ", "Vertrag")
        service.apply(upload, "Rechnung", findings, write=write)
        assert field.value == "Vertrag" and field.source == "mensch" and field.open is False


def test_typ_der_ki_steht_in_der_dokumentliste_solange_er_in_paperless_fehlt(client, paperless_mock):
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).create(filename="a.pdf", chosen_type=None)
        upload.paperless_doc_id, upload.status = 42, UploadStatus.DONE.value
        RecordService(session).apply(upload, "Rechnung", [], write=False)
    paperless_mock.get("/api/documents/42/").respond(200, json={"id": 42, "title": "a", "document_type": None})
    assert client.get("/api/documents/42").json()["document_type"] == "Rechnung"
