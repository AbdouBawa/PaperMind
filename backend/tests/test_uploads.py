"""Uploads: Annahme, Ablehnung, Weitergabe an Paperless und Statusverfolgung."""

import httpx

from tests.conftest import TEST_TOKEN, TYPE_IDS, paginated

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
TASK_ID = "11111111-2222-3333-4444-555555555555"


def post_upload(client, *, name="rechnung.pdf", content=PDF_BYTES, document_type="Rechnung", **form):
    data = {"document_type": document_type, **form} if document_type else form
    return client.post("/api/uploads", files={"file": (name, content)}, data=data)


def mock_post_document(paperless_mock, task_id=TASK_ID):
    return paperless_mock.post("/api/documents/post_document/").respond(200, json=task_id)


def mock_task(paperless_mock, **task):
    results = [{"task_id": TASK_ID, **task}] if task else []
    return paperless_mock.get("/api/tasks/").respond(200, json=paginated(results))


# ------------------------------------------------------------------ Erfolg


def test_upload_wird_an_paperless_weitergegeben_und_gespeichert(client, paperless_mock):
    route = mock_post_document(paperless_mock)

    response = post_upload(client, name="rechnung.pdf", document_type="Rechnung")

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "rechnung.pdf"
    assert body["chosen_type"] == "Rechnung"
    assert body["status"] == "wird_verarbeitet"
    assert body["paperless_task_id"] == TASK_ID
    assert body["paperless_doc_id"] is None

    # Paperless bekommt Datei, Titel und die ID des gewählten Typs, der Token steht im Kopf
    sent = route.calls.last.request
    payload = sent.content
    assert sent.headers["Authorization"] == f"Token {TEST_TOKEN}"
    assert b'name="document"; filename="rechnung.pdf"' in payload
    assert PDF_BYTES in payload
    assert f'name="document_type"\r\n\r\n{TYPE_IDS["Rechnung"]}'.encode() in payload
    assert b'name="title"\r\n\r\nrechnung' in payload


def test_upload_ohne_typ_nutzt_sonstiges(client, paperless_mock):
    mock_post_document(paperless_mock)

    body = post_upload(client, document_type=None).json()

    assert body["chosen_type"] == "Sonstiges"


def test_upload_mit_titel_und_praefix(settings, paperless_mock):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import existing_types_payload

    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    route = mock_post_document(paperless_mock)
    prefixed = settings.model_copy(update={"upload_title_prefix": "[PaperMind-Test] "})

    with TestClient(create_app(prefixed)) as client:
        post_upload(client, name="scan.png", content=PNG_BYTES, title="Stromrechnung März")

    assert 'name="title"\r\n\r\n[PaperMind-Test] Stromrechnung März'.encode() in route.calls.last.request.content


def test_bild_wird_angenommen(client, paperless_mock):
    mock_post_document(paperless_mock)

    assert post_upload(client, name="Scan.PNG", content=PNG_BYTES).status_code == 201


# -------------------------------------------------------------- Ablehnung


def test_falsches_format_wird_abgelehnt(client, paperless_mock):
    route = mock_post_document(paperless_mock)

    response = post_upload(client, name="notizen.txt", content=b"nur Text")

    assert response.status_code == 415
    assert response.json()["code"] == "unsupported_file_type"
    assert "nicht unterstütztes Format" in response.json()["detail"]
    assert not route.called
    assert client.get("/api/uploads").json() == []


def test_umbenannte_datei_wird_am_inhalt_erkannt(client, paperless_mock):
    route = mock_post_document(paperless_mock)

    response = post_upload(client, name="getarnt.pdf", content=b"Ich bin gar kein PDF")

    assert response.status_code == 415
    assert "passt nicht zur Endung" in response.json()["detail"]
    assert not route.called


def test_zu_grosse_datei_wird_abgelehnt(client, paperless_mock):
    route = mock_post_document(paperless_mock)
    too_big = b"%PDF-1.4\n" + b"0" * (1024 * 1024)  # Grenze im Test: 1 MB

    response = post_upload(client, name="riesig.pdf", content=too_big)

    assert response.status_code == 413
    assert response.json()["code"] == "file_too_large"
    assert "größer als die erlaubten 1 MB" in response.json()["detail"]
    assert not route.called


def test_leere_datei_wird_abgelehnt(client, paperless_mock):
    response = post_upload(client, name="leer.pdf", content=b"")

    assert response.status_code == 400
    assert response.json()["code"] == "empty_file"


def test_unbekannter_typ_wird_abgelehnt(client, paperless_mock):
    response = post_upload(client, document_type="Gibt es nicht")

    assert response.status_code == 422
    assert "Unbekannter Dokumenttyp" in response.json()["detail"]


def test_fehlende_datei_ergibt_422(client):
    assert client.post("/api/uploads", data={"document_type": "Rechnung"}).status_code == 422


# --------------------------------------------- Paperless nicht erreichbar


def test_paperless_nicht_erreichbar_ergibt_503_und_upload_bleibt_als_fehler(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").mock(side_effect=httpx.ConnectError("aus"))

    response = post_upload(client)

    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "paperless_unreachable"
    assert "nicht erreichbar" in body["detail"]

    stored = client.get(f"/api/uploads/{body['upload_id']}").json()
    assert stored["status"] == "fehler"
    assert "nicht erreichbar" in stored["error_text"]
    assert stored["paperless_task_id"] is None


def test_zeitueberschreitung_ergibt_503(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").mock(side_effect=httpx.ReadTimeout("zu langsam"))

    response = post_upload(client)

    assert response.status_code == 503
    assert "nicht rechtzeitig" in response.json()["detail"]


def test_fehler_von_paperless_ergibt_502_und_upload_bleibt_als_fehler(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").respond(500, text="Internal Server Error")

    response = post_upload(client)

    assert response.status_code == 502
    assert response.json()["code"] == "paperless_error"
    assert client.get("/api/uploads").json()[0]["status"] == "fehler"


def test_abgelehnter_token_ergibt_502_ohne_token_in_der_antwort(client, paperless_mock):
    paperless_mock.post("/api/documents/post_document/").respond(401, json={"detail": "Invalid token."})

    response = post_upload(client)

    assert response.status_code == 502
    assert response.json()["code"] == "paperless_auth_failed"
    assert TEST_TOKEN not in response.text


# ----------------------------------------------------------- Statusabfrage


def test_status_bleibt_in_arbeit_solange_paperless_arbeitet(client, paperless_mock):
    mock_post_document(paperless_mock)
    upload_id = post_upload(client).json()["id"]

    mock_task(paperless_mock)  # Aufgabe noch unbekannt
    assert client.get(f"/api/uploads/{upload_id}").json()["status"] == "wird_verarbeitet"

    mock_task(paperless_mock, status="started", related_document_ids=[], result_data=None)
    assert client.get(f"/api/uploads/{upload_id}").json()["status"] == "wird_verarbeitet"


def test_status_wird_fertig_mit_dokument_id(client, paperless_mock):
    mock_post_document(paperless_mock)
    upload_id = post_upload(client).json()["id"]
    route = mock_task(
        paperless_mock, status="success", related_document_ids=[42], result_data={"document_id": 42}
    )

    body = client.get(f"/api/uploads/{upload_id}").json()

    assert body["status"] == "fertig"
    assert body["paperless_doc_id"] == 42
    assert route.calls.last.request.url.params["task_id"] == TASK_ID

    # Ein fertiger Upload wird nicht noch einmal bei Paperless nachgefragt
    calls_before = route.call_count
    client.get(f"/api/uploads/{upload_id}")
    assert route.call_count == calls_before


def test_status_wird_fehler_mit_meldung_von_paperless(client, paperless_mock):
    mock_post_document(paperless_mock)
    upload_id = post_upload(client).json()["id"]
    mock_task(
        paperless_mock,
        status="failure",
        related_document_ids=[],
        result_data={"error_type": "ConsumerError", "error_message": "datei.pdf: InputFileError: "},
    )

    body = client.get(f"/api/uploads/{upload_id}").json()

    assert body["status"] == "fehler"
    assert body["error_text"] == "Paperless konnte die Datei nicht verarbeiten: datei.pdf: InputFileError"
    assert body["paperless_doc_id"] is None


def test_statusabfrage_uebersteht_ausfall_von_paperless(client, paperless_mock):
    mock_post_document(paperless_mock)
    upload_id = post_upload(client).json()["id"]
    paperless_mock.get("/api/tasks/").mock(side_effect=httpx.ConnectError("aus"))

    response = client.get(f"/api/uploads/{upload_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "wird_verarbeitet"


def test_liste_zeigt_neueste_zuerst_und_gleicht_status_ab(client, paperless_mock):
    mock_post_document(paperless_mock)
    post_upload(client, name="erste.pdf")
    post_upload(client, name="zweite.pdf")
    mock_task(paperless_mock, status="success", related_document_ids=[7], result_data=None)

    items = client.get("/api/uploads").json()

    assert [item["filename"] for item in items] == ["zweite.pdf", "erste.pdf"]
    assert {item["status"] for item in items} == {"fertig"}
    assert {item["paperless_doc_id"] for item in items} == {7}


def test_unbekannter_upload_ergibt_404(client):
    response = client.get("/api/uploads/999")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_upload_grenzen_fuer_die_oberflaeche(client):
    body = client.get("/api/uploads/config").json()

    assert body == {
        "max_upload_mb": 1,
        "allowed_extensions": [".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"],
    }
