"""Stapel trennen (F04): Entscheidung je Seite, Teilen, Prüfen, nachträglich teilen und verbinden."""

import io
import json

import pytest
from docling_core.types.doc import DocItemLabel, DoclingDocument, Size
from fastapi.testclient import TestClient

from app.db.models import DocumentChunk, ReadState, Stack, Upload
from app.db.repositories.uploads import UploadRepository
from app.features.extraction.model import ExtractionInvalidError, ExtractionOfflineError
from app.features.search.chunking import page_texts
from app.features.splitting.detect import PageNumber, find_starts, page_number
from app.features.splitting.pages import blank_pages, build_pdf, page_count, select_pages
from app.features.splitting.service import page_groups
from app.main import create_app
from tests.conftest import existing_types_payload
from tests.doc_helpers import prov
from tests.test_extraction import FakeJsonModel, fields_answer
from tests.test_search_service import FakeEmbedder
from tests.test_uploads import mock_post_document

LETTER = "Stadtwerke, 12345 Musterstadt\n02.12.2026\nSehr geehrte Frau Muster,\nIhre Rechnung"
OTHER = "Kita Sonne, 12345 Musterstadt\n05.01.2027\nLiebe Eltern,\nam Montag ist zu."
MORE = "Zählerstand alt 100, neu 200"


class SplitModel(FakeJsonModel):
    """Antwortet zum Seitenwechsel mit ``page_answers`` der Reihe nach, sonst wie ``FakeJsonModel``."""

    def __init__(self, *answers):
        super().__init__({"typ": "Sonstiges"}, fields_answer())
        self.page_answers = list(answers)
        self.asked = 0

    def complete_json(self, system, user, schema, max_tokens):
        if "neues_dokument" not in schema["properties"]:
            if not self.answers:
                self.answers = [{"typ": "Sonstiges"}, fields_answer()]
            return super().complete_json(system, user, schema, max_tokens)
        self.asked += 1
        answer = self.page_answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return {"grund": "Test", "neues_dokument": answer}


def pdf_of(*texts) -> bytes:
    """Echte PDF, damit Zählen und Ausschneiden echt sind. Eine leere Seite ist wirklich weiß."""
    from PIL import Image, ImageDraw

    images = []
    for text in texts:
        image = Image.new("RGB", (400, 560), "white")
        ImageDraw.Draw(image).multiline_text((40, 60), text or "", fill="black")
        images.append(image)
    buffer = io.BytesIO()
    images[0].save(buffer, "PDF", save_all=True, append_images=images[1:])
    return buffer.getvalue()


def doc_of(*texts) -> DoclingDocument:
    doc = DoclingDocument(name="stapel")
    for number, text in enumerate(texts, start=1):
        doc.add_page(page_no=number, size=Size(width=1000, height=2000))
        for line in filter(None, text.split("\n")):
            doc.add_text(DocItemLabel.TEXT, line, prov=prov(number, 100, 100, 900, 160))
    return doc


class PagesReader:
    def __init__(self, *texts):
        self.texts = texts
        self.calls = 0
        self.error = None

    def read(self, content, filename):
        self.calls += 1
        if self.error:
            raise self.error
        return doc_of(*self.texts), len(self.texts)


# ------------------------------------------------------------- Entscheidung


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Rechnung 4711  Seite 2 von 3", PageNumber(2, 3)),
        ("Text\nSeite 1/2", PageNumber(1, 2)),
        ("- 3 -", PageNumber(3, None)),
        ("Seite 4", PageNumber(4, None)),
        ("Siehe Erläuterung auf Seite 4 des Bescheids", None),
        ("Seite 5 von 3", None),
        ("Seite 1 von 2\nSeite 2 von 2", None),
    ],
)
def test_seitenzahl_erkennen(text, expected):
    assert page_number(text) == expected


def test_seitenzahl_entscheidet_ohne_ki():
    model = SplitModel()
    starts = find_starts([f"{LETTER}\nSeite 1 von 2", "Seite 2 von 2", f"{OTHER}\nSeite 1 von 1"], set(), model)
    assert [(s.page, s.new, s.sure) for s in starts] == [(2, False, True), (3, True, True)]
    assert model.asked == 0


@pytest.mark.parametrize(
    ("second", "answer", "new", "sure"),
    [
        (OTHER, "ja", True, True),
        (MORE, "nein", False, True),
        # KI und Aussehen widersprechen sich
        (MORE, "ja", True, False),
        (OTHER, "nein", False, False),
        (OTHER, "unklar", True, False),
        (OTHER, "vielleicht", True, False),
        (OTHER, ExtractionInvalidError("kaputt"), True, False),
        ("", "ja", True, False),
    ],
)
def test_nur_einigkeit_ist_sicher(second, answer, new, sure):
    [start] = find_starts([LETTER, second], set(), SplitModel(answer))
    assert (start.new, start.sure) == (new, sure)


def test_unvollstaendiger_brief_und_falsche_seitenzahl_sind_unsicher():
    [gap] = find_starts([f"{LETTER}\nSeite 1 von 3", OTHER], set(), SplitModel("ja"))
    [jump] = find_starts([f"{LETTER}\nSeite 1 von 3", "Seite 3 von 3"], set(), SplitModel("nein"))
    assert not gap.sure and not jump.sure


def test_leere_rueckseiten_fallen_weg_fotos_nicht():
    pdf = pdf_of(LETTER, "", OTHER)
    assert blank_pages(pdf, "a.pdf", [LETTER, "", OTHER]) == {2}
    assert blank_pages(pdf, "a.pdf", ["", "", OTHER]) == {2}  # Seite 1 ist ohne Text, aber nicht leer
    assert page_groups(5, [3], {2, 5}) == [[1], [3, 4]]
    assert page_groups(3, [2], {1}) == [[2, 3]]


def test_seiten_ausschneiden_und_verbinden():
    first, second = pdf_of(LETTER, MORE, OTHER), pdf_of(OTHER, MORE)
    part = build_pdf([(first, "a.pdf", [1, 3]), (second, "b.pdf", [2])])
    assert page_count(part, "c.pdf") == 3
    assert part != build_pdf([(first, "a.pdf", [1, 3]), (second, "b.pdf", [2])])
    chosen = select_pages(doc_of(LETTER, MORE, OTHER), [2, 3])
    assert page_texts(chosen, 2) == [MORE, OTHER]
    assert page_count(b"%PDF-1.4 kaputt", "x.pdf") == 1


# ------------------------------------------------------------- Ganzer Ablauf


@pytest.fixture
def make_client(settings, paperless_mock):
    """App mit Leser und Sprachmodell aus dem Test. Die Warteschlange läuft im Hintergrund wie in echt."""
    opened = []

    def _make(texts, *answers):
        settings.read_after_upload = True
        reader, model = PagesReader(*texts), SplitModel(*answers)
        paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
        app = create_app(settings, embedder=FakeEmbedder(), reader=reader, extraction_model=model)
        # Der Test arbeitet die Aufträge selbst ab
        test_client = TestClient(app)
        test_client.__enter__()
        opened.append(test_client)
        app.state.reading_queue.stop()
        test_client.reader, test_client.model = reader, model
        return test_client

    yield _make
    for test_client in opened:
        test_client.__exit__(None, None, None)


def send(client, texts, **data):
    files = {"file": ("stapel.pdf", pdf_of(*texts), "application/pdf")}
    return client.post("/api/uploads", files=files, data=data).json()


def work(client):
    """Alles Wartende nacheinander, wie der Lese-Thread."""
    queue = client.app.state.reading_queue
    while not queue._queue.empty():
        upload_id = queue._queue.get()
        if upload_id is not None:
            queue.process(upload_id)


def by_id(client):
    return {upload["id"]: upload for upload in client.get("/api/uploads").json()}


def test_sicherer_stapel_wird_von_selbst_geteilt(make_client, paperless_mock):
    texts = [f"{LETTER}\nSeite 1 von 2", "Seite 2 von 2", "", OTHER]
    client = make_client(texts, "ja")
    route = mock_post_document(paperless_mock)
    sent = send(client, texts, document_type="Rechnung")
    assert sent["status"] == "wird_getrennt" and not route.called

    work(client)

    uploads = by_id(client)
    assert uploads[sent["id"]]["status"] == "getrennt"
    first, second = uploads[sent["id"] + 1], uploads[sent["id"] + 2]
    assert (first["filename"], second["filename"]) == ("stapel-1.pdf", "stapel-2.pdf")
    # Die Wahl beim Hochladen galt dem Stapel, nicht jedem Brief darin
    assert first["chosen_type"] is None
    assert (first["read_status"], first["read_pages"], second["read_pages"]) == ("fertig", 2, 1)
    assert first["extract_status"] == "fertig"
    # Jede Seite wurde nur einmal gelesen
    assert client.reader.calls == 1
    client.portal.call(client.app.state.handover.flush)
    assert route.call_count == 2


def test_mehrseitiger_brief_bleibt_die_eine_datei(make_client, paperless_mock):
    texts = [LETTER, MORE]
    client = make_client(texts, "nein")
    route = mock_post_document(paperless_mock)
    sent = send(client, texts)
    work(client)
    assert len(by_id(client)) == 1 and by_id(client)[sent["id"]]["read_pages"] == 2
    client.portal.call(client.app.state.handover.flush)
    assert route.call_count == 1


def test_unsicherer_stapel_wartet_bis_der_mensch_entscheidet(make_client, paperless_mock):
    texts = [LETTER, OTHER, MORE]
    client = make_client(texts, ExtractionInvalidError("kaputt"), "nein")
    route = mock_post_document(paperless_mock)
    upload_id = send(client, texts)["id"]
    work(client)
    client.portal.call(client.app.state.handover.flush)
    assert not route.called and by_id(client)[upload_id]["status"] == "trennung_offen"

    [stack] = client.get("/api/stacks").json()
    assert (stack["upload_id"], stack["pages"], stack["blank"]) == (upload_id, 3, [])
    assert [(s["page"], s["new"], s["sure"]) for s in stack["starts"]] == [(2, True, False), (3, False, True)]
    page = client.get(f"/api/stacks/{upload_id}/pages/2")
    assert page.headers["content-type"] == "image/jpeg" and page.content[:2] == b"\xff\xd8"
    assert client.get(f"/api/stacks/{upload_id}/pages/4").status_code == 404
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [4]}).status_code == 422

    created = client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).json()["upload_ids"]
    assert len(created) == 2 and client.get("/api/stacks").json() == []
    # Zweiter Klick
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).status_code == 409
    work(client)
    assert client.reader.calls == 1
    assert [by_id(client)[i]["extract_status"] for i in created] == ["fertig", "fertig"]


def test_mensch_sagt_ein_dokument(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, "unklar")
    mock_post_document(paperless_mock)
    upload_id = send(client, texts)["id"]
    work(client)
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": []}).json() == {"upload_ids": [upload_id]}
    work(client)
    upload = by_id(client)[upload_id]
    assert (upload["status"], upload["read_pages"], upload["extract_status"]) == ("hochgeladen", 2, "fertig")
    assert client.reader.calls == 1


def test_ki_aus_wartet_und_wird_nachgeholt(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, ExtractionOfflineError("LM Studio aus"), "ja")
    upload_id = send(client, texts)["id"]
    work(client)
    upload = by_id(client)[upload_id]
    assert (upload["status"], upload["read_status"], upload["read_error"]) == (
        "wird_getrennt",
        "wartet",
        "LM Studio aus",
    )
    client.app.state.reading_queue.enqueue(upload_id)
    work(client)
    assert by_id(client)[upload_id]["status"] == "getrennt" and client.reader.calls == 1


def test_lesen_gescheitert_fragt_den_menschen(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts)
    client.reader.error = RuntimeError("kaputt")
    upload_id = send(client, texts)["id"]
    work(client)
    [stack] = client.get("/api/stacks").json()
    assert stack["pages"] == 2 and not stack["starts"][0]["sure"]
    client.reader.error = None
    created = client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).json()["upload_ids"]
    work(client)
    assert client.reader.calls == 3 and len(created) == 2


# ------------------------------------------------------------- Nachträglich


@pytest.fixture
def filed(make_client, paperless_mock):
    """Ein abgelegter, fälschlich zusammengebliebener Stapel (Dokument 50)."""
    texts = [LETTER, OTHER]
    client = make_client(texts, "nein")
    client.model.page_answers = ["unklar"]
    mock_post_document(paperless_mock)
    upload_id = send(client, texts)["id"]
    work(client)
    client.post(f"/api/stacks/{upload_id}/split", json={"starts": []})
    work(client)
    file_away(client, upload_id, 50)
    return client, upload_id


def file_away(client, upload_id, document_id):
    with client.app.state.session_factory() as session:
        upload = session.get(Upload, upload_id)
        upload.status, upload.paperless_doc_id = "fertig", document_id
        session.commit()


def mock_document(paperless_mock, document_id):
    paperless_mock.get(f"/api/documents/{document_id}/").respond(
        200, json={"id": document_id, "title": f"Brief {document_id}", "original_file_name": "a.pdf"}
    )
    return paperless_mock.patch(f"/api/documents/{document_id}/").respond(200, json={"id": document_id})


def titles(route):
    return [json.loads(call.request.content)["title"] for call in route.calls]


def test_abgelegtes_dokument_nachtraeglich_teilen(filed, paperless_mock):
    client, upload_id = filed
    patched = mock_document(paperless_mock, 50)
    assert client.get(f"/api/stacks/{upload_id}").json()["pages"] == 2
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": []}).status_code == 422

    created = client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).json()["upload_ids"]
    work(client)

    assert titles(patched)[-1] == "[ersetzt] Brief 50"
    uploads = by_id(client)
    assert uploads[upload_id]["status"] == "ersetzt" and uploads[upload_id]["read_error"] is None
    # Das alte Dokument lässt sich nicht mehr im Chat befragen, seine Angaben gelten nicht mehr
    assert client.get(f"/api/chat/documents/{upload_id}").status_code == 404
    with client.app.state.session_factory() as session:
        assert UploadRepository(session).find_by_paperless_id(50) is None
    assert client.post("/api/documents/50/read").status_code == 422
    assert [uploads[i]["read_status"] for i in created] == ["fertig", "fertig"]
    # Das alte Dokument steht nicht mehr in der Suche
    hits = client.app.state.search_service.search("Rechnung", limit=5)
    assert upload_id not in {hit.upload_id for hit in hits}
    assert client.post(f"/api/uploads/{upload_id}/retry").status_code == 422


def test_zwei_dokumente_verbinden_ohne_neu_zu_lesen(filed, paperless_mock):
    client, upload_id = filed
    mock_document(paperless_mock, 50)
    created = client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).json()["upload_ids"]
    work(client)
    for number, child_id in enumerate(created, start=60):
        file_away(client, child_id, number)
        mock_document(paperless_mock, number)
    assert client.get(f"/api/stacks/{created[0]}").json()["next_id"] == created[1]

    [merged] = client.post(f"/api/stacks/{created[0]}/merge", json={"with_upload_id": created[1]}).json()["upload_ids"]
    work(client)

    upload = by_id(client)[merged]
    assert (upload["read_status"], upload["read_pages"], upload["extract_status"]) == ("fertig", 2, "fertig")
    assert client.reader.calls == 1
    assert [by_id(client)[i]["status"] for i in created] == ["ersetzt", "ersetzt"]


def test_paperless_aus_oder_geschuetzt_aendert_nichts(filed, paperless_mock):
    client, upload_id = filed
    mock_document(paperless_mock, 50)
    paperless_mock.patch("/api/documents/50/").respond(500)
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).status_code == 502
    assert by_id(client)[upload_id]["status"] == "fertig"
    file_away(client, upload_id, 3)
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).status_code == 422


def test_scheitert_das_teilen_kommt_der_titel_zurueck(filed, paperless_mock, monkeypatch):
    client, upload_id = filed
    patched = mock_document(paperless_mock, 50)

    def broken(*_):
        raise ExtractionInvalidError("Platte voll")

    monkeypatch.setattr(client.app.state.stacks, "split", broken)
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).status_code == 502
    assert titles(patched) == ["[ersetzt] Brief 50", "Brief 50"]


def test_neustart_nach_dem_teilen_liest_die_teile_nach(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, "ja")
    upload_id = send(client, texts)["id"]
    client.app.state.reading_queue.process(upload_id)
    with client.app.state.session_factory() as session:
        waiting = [state.upload_id for state in session.query(ReadState).filter_by(status="wartet")]
        assert waiting == [upload_id + 1, upload_id + 2]
        assert session.get(Stack, upload_id).doc_json


def test_abbruch_vor_dem_lesestand_bringt_den_stapel_nicht_in_die_suche(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, "ja")
    upload_id = send(client, texts)["id"]
    client.app.state.reading_queue.process(upload_id)
    with client.app.state.session_factory() as session:
        state = session.get(ReadState, upload_id)
        state.status, state.pages = "liest", None
        session.commit()
    client.app.state.reading_queue.process(upload_id)
    with client.app.state.session_factory() as session:
        assert session.query(DocumentChunk).filter_by(upload_id=upload_id).count() == 0


def test_abbruch_beim_ersetzen_wird_beim_start_aufgeraeumt(filed, paperless_mock):
    client, upload_id = filed
    with client.app.state.session_factory() as session:
        session.get(Upload, upload_id).status = "ersetzt"
        session.commit()
        assert session.query(DocumentChunk).filter_by(upload_id=upload_id).count() > 0
    client.app.state.stacks.finish_replacing()
    with client.app.state.session_factory() as session:
        assert session.query(DocumentChunk).filter_by(upload_id=upload_id).count() == 0


def test_trennung_vor_leerer_seite_schickt_abgelegtes_nicht_erneut(filed, paperless_mock):
    client, upload_id = filed
    patched = mock_document(paperless_mock, 50)
    with client.app.state.session_factory() as session:
        stack = session.get(Stack, upload_id) or Stack(upload_id=upload_id, pages=2)
        stack.blank_json = "[2]"
        session.add(stack)
        session.commit()
    assert client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).status_code == 422
    assert by_id(client)[upload_id]["status"] == "fertig" and titles(patched)[-1] == "Brief 50"


def test_stapel_darf_neu_kommen_wenn_alle_teile_in_paperless_geloescht_sind(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, "ja")
    upload_id = send(client, texts)["id"]
    work(client)
    for number, child_id in enumerate((upload_id + 1, upload_id + 2), start=60):
        file_away(client, child_id, number)
    mock_document(paperless_mock, 60)
    paperless_mock.get("/api/documents/61/").respond(404)
    handover = client.app.state.handover
    assert client.portal.call(handover.forget_deleted, upload_id) is False
    paperless_mock.get("/api/documents/60/").respond(404)
    assert client.portal.call(handover.forget_deleted, upload_id) is True
    assert by_id(client)[upload_id]["status"] == "fehler"
