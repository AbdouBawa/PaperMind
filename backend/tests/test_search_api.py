"""GET /api/search: Form der Antwort und Fehlerfälle."""

from tests.doc_helpers import make_letter


def _index(client):
    service = client.app.state.search_service
    service.index_document(1, make_letter(heading="Bewilligung", paragraph="Die Heizkosten werden monatlich gezahlt."))
    service.index_document(
        2, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen.")
    )


def test_suche_liefert_treffer_mit_seite_und_rahmen(search_client):
    _index(search_client)
    response = search_client.get("/api/search", params={"q": "Widerspruch einlegen"})
    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "Widerspruch einlegen"
    hit = body["hits"][0]
    assert hit["upload_id"] == 2
    assert hit["pages"] == [1]
    assert len(hit["boxes"]["1"][0]) == 4


def test_limit_und_filter(search_client):
    _index(search_client)
    hits = search_client.get("/api/search", params={"q": "Heizkosten", "limit": 1}).json()["hits"]
    assert len(hits) == 1
    only_two = search_client.get("/api/search", params={"q": "Heizkosten", "upload_id": 2}).json()["hits"]
    assert {h["upload_id"] for h in only_two} == {2}


def test_leere_frage_gibt_422_mit_deutscher_meldung(search_client):
    for q in ("", "   "):
        response = search_client.get("/api/search", params={"q": q})
        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


def test_fehlende_frage_und_ungueltiges_limit(search_client):
    assert search_client.get("/api/search").status_code == 422
    assert search_client.get("/api/search", params={"q": "x", "limit": 0}).status_code == 422
    assert search_client.get("/api/search", params={"q": "x", "limit": 21}).status_code == 422


def test_ohne_dokumente_leere_trefferliste(search_client):
    assert search_client.get("/api/search", params={"q": "Heizkosten"}).json()["hits"] == []
