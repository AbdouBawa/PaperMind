"""Dokumente: Liste mit Suche und Filtern, Detail, Datei-Durchreichung, Änderungen."""

import json

import httpx

from tests.conftest import TEST_TOKEN, TYPE_IDS, paginated


def paperless_document(doc_id=1, **overrides) -> dict:
    return {
        "id": doc_id,
        "title": "Stromrechnung März",
        "document_type": TYPE_IDS["Rechnung"],
        "correspondent": 5,
        "created": "2026-03-14",
        "added": "2026-03-15T09:30:00+01:00",
        "mime_type": "application/pdf",
        "page_count": 2,
        "original_file_name": "strom.pdf",
        "content": "Sehr langer Volltext, der nicht in die Liste gehört",
        **overrides,
    }


def mock_correspondents(paperless_mock):
    return paperless_mock.get("/api/correspondents/").respond(
        200, json=paginated([{"id": 5, "name": "Stadtwerke Musterstadt"}])
    )


# ------------------------------------------------------------------- Liste


def test_liste_ist_schlank_und_loest_namen_auf(client, paperless_mock):
    mock_correspondents(paperless_mock)
    route = paperless_mock.get("/api/documents/").respond(
        200, json=paginated([paperless_document(1), paperless_document(2, correspondent=None, document_type=None)])
    )

    response = client.get("/api/documents")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2 and body["page"] == 1 and body["page_size"] == 20
    assert body["results"][0] == {
        "id": 1,
        "title": "Stromrechnung März",
        "document_type": "Rechnung",
        "document_type_id": TYPE_IDS["Rechnung"],
        "correspondent": "Stadtwerke Musterstadt",
        "created": "2026-03-14",
        "added": "2026-03-15T09:30:00+01:00",
        "mime_type": "application/pdf",
        "page_count": 2,
        "original_file_name": "strom.pdf",
        "upload_id": None,
        "person": None,
    }
    assert body["results"][1]["document_type"] is None
    assert body["results"][1]["correspondent"] is None
    # Standard: neueste zuerst, nur die nötigen Felder werden angefragt
    sent = route.calls.last.request.url.params
    assert sent["ordering"] == "-created"
    assert "content" not in sent["fields"].split(",")


def test_suche_filter_sortierung_und_seite_werden_uebersetzt(client, paperless_mock):
    route = paperless_mock.get("/api/documents/").respond(200, json=paginated([]))

    response = client.get(
        "/api/documents",
        params={
            "q": " strom ",
            "type": "Rechnung",
            "date_from": "2026-01-01",
            "date_to": "2026-12-31",
            "sort": "title",
            "page": 3,
            "page_size": 10,
        },
    )

    assert response.status_code == 200
    sent = dict(route.calls.last.request.url.params)
    assert sent["title_content"] == "strom"
    assert sent["document_type__id"] == str(TYPE_IDS["Rechnung"])
    assert sent["created__date__gte"] == "2026-01-01"
    assert sent["created__date__lte"] == "2026-12-31"
    assert sent["ordering"] == "title"
    assert sent["page"] == "3" and sent["page_size"] == "10"


def test_unbekannter_filtertyp_und_unbekannte_sortierung_ergeben_422(client, paperless_mock):
    assert client.get("/api/documents", params={"type": "Quatsch"}).status_code == 422
    assert client.get("/api/documents", params={"sort": "geheim"}).status_code == 422
    assert client.get("/api/documents", params={"page_size": 1000}).status_code == 422


def test_umgekehrter_zeitraum_ergibt_422(client, paperless_mock):
    response = client.get("/api/documents", params={"date_from": "2026-05-01", "date_to": "2026-01-01"})

    assert response.status_code == 422
    assert "Zeitraum" in response.json()["detail"]


def test_seite_hinter_dem_ende_ist_leer_statt_fehler(client, paperless_mock):
    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.params["page"] != "1":
            return httpx.Response(404, json={"detail": "Invalid page."})
        return httpx.Response(200, json={"count": 4, "next": None, "results": [paperless_document()]})

    paperless_mock.get("/api/documents/").mock(side_effect=respond)

    body = client.get("/api/documents", params={"page": 99}).json()

    assert body == {"count": 4, "page": 99, "page_size": 20, "results": []}


def test_liste_meldet_ausfall_von_paperless_als_503(client, paperless_mock):
    paperless_mock.get("/api/documents/").mock(side_effect=httpx.ConnectError("aus"))

    response = client.get("/api/documents")

    assert response.status_code == 503
    assert response.json()["code"] == "paperless_unreachable"


def test_fremder_typ_aus_paperless_wird_mit_namen_angezeigt(client, paperless_mock):
    mock_correspondents(paperless_mock)
    paperless_mock.get("/api/documents/").respond(200, json=paginated([paperless_document(document_type=1)]))
    # Typ 1 kennt das Backend noch nicht und fragt deshalb in Paperless nach
    paperless_mock.get("/api/document_types/").respond(
        200,
        json=paginated([{"id": 1, "name": "Bescheid"}] + [{"id": i, "name": n} for n, i in TYPE_IDS.items()]),
    )

    body = client.get("/api/documents").json()

    assert body["results"][0]["document_type"] == "Bescheid"


# ------------------------------------------------------------------ Detail


def test_detail_liefert_metadaten(client, paperless_mock):
    mock_correspondents(paperless_mock)
    paperless_mock.get("/api/documents/7/").respond(200, json=paperless_document(7))

    body = client.get("/api/documents/7").json()

    assert body["id"] == 7
    assert body["document_type"] == "Rechnung"
    assert body["correspondent"] == "Stadtwerke Musterstadt"
    assert "content" not in body


def test_unbekanntes_dokument_ergibt_404(client, paperless_mock):
    paperless_mock.get("/api/documents/404/").respond(404, json={"detail": "Not found."})

    response = client.get("/api/documents/404")

    assert response.status_code == 404
    assert response.json()["detail"] == "Dokument 404 gibt es nicht."


# ------------------------------------------------------------------- Datei


def test_vorschau_wird_durchgereicht(client, paperless_mock):
    route = paperless_mock.get("/api/documents/7/preview/").respond(
        200,
        content=b"%PDF-vorschau",
        headers={"content-type": "application/pdf", "content-disposition": 'inline; filename="strom.pdf"'},
    )

    response = client.get("/api/documents/7/file")

    assert response.status_code == 200
    assert response.content == b"%PDF-vorschau"
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'inline; filename="strom.pdf"'
    # Der Token geht an Paperless, aber nie zurück an den Browser
    assert route.calls.last.request.headers["Authorization"] == f"Token {TEST_TOKEN}"
    assert TEST_TOKEN not in str(response.headers)


def test_download_holt_das_original(client, paperless_mock):
    route = paperless_mock.get("/api/documents/7/download/").respond(
        200,
        content=b"original",
        headers={"content-type": "application/pdf", "content-disposition": 'attachment; filename="strom.pdf"'},
    )

    response = client.get("/api/documents/7/file", params={"download": "true"})

    assert response.content == b"original"
    assert response.headers["content-disposition"].startswith("attachment")
    assert route.calls.last.request.url.params["original"] == "true"


def test_thumbnail_wird_durchgereicht(client, paperless_mock):
    paperless_mock.get("/api/documents/7/thumb/").respond(
        200, content=b"webp-daten", headers={"content-type": "image/webp"}
    )

    response = client.get("/api/documents/7/thumb")

    assert response.content == b"webp-daten"
    assert response.headers["content-type"] == "image/webp"
    assert "max-age=300" in response.headers["cache-control"]


def test_datei_zu_unbekanntem_dokument_ergibt_404(client, paperless_mock):
    paperless_mock.get("/api/documents/404/preview/").respond(404)

    response = client.get("/api/documents/404/file")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


# ---------------------------------------------------------------- Ändern


def test_patch_schreibt_titel_und_typ_nach_paperless(client, paperless_mock):
    mock_correspondents(paperless_mock)
    route = paperless_mock.patch("/api/documents/7/").respond(
        200, json=paperless_document(7, title="Neuer Titel", document_type=TYPE_IDS["Vertrag"])
    )

    response = client.patch("/api/documents/7", json={"title": "  Neuer Titel ", "document_type": "Vertrag"})

    assert response.status_code == 200
    assert json.loads(route.calls.last.request.content) == {
        "title": "Neuer Titel",
        "document_type": TYPE_IDS["Vertrag"],
    }
    assert response.json()["title"] == "Neuer Titel"
    assert response.json()["document_type"] == "Vertrag"


def test_patch_aendert_nur_gesendete_felder(client, paperless_mock):
    mock_correspondents(paperless_mock)
    route = paperless_mock.patch("/api/documents/7/").respond(200, json=paperless_document(7))

    client.patch("/api/documents/7", json={"document_type": "Mahnung"})

    assert json.loads(route.calls.last.request.content) == {"document_type": TYPE_IDS["Mahnung"]}


def test_patch_lehnt_leere_und_ungueltige_eingaben_ab(client, paperless_mock):
    route = paperless_mock.patch("/api/documents/7/").respond(200, json=paperless_document(7))

    assert client.patch("/api/documents/7", json={}).status_code == 422
    assert client.patch("/api/documents/7", json={"title": "   "}).status_code == 422
    assert client.patch("/api/documents/7", json={"title": "x" * 129}).status_code == 422
    assert client.patch("/api/documents/7", json={"document_type": "Quatsch"}).status_code == 422
    assert not route.called


def test_patch_auf_unbekanntes_dokument_ergibt_404(client, paperless_mock):
    paperless_mock.patch("/api/documents/404/").respond(404, json={"detail": "Not found."})

    assert client.patch("/api/documents/404", json={"title": "Egal"}).status_code == 404
