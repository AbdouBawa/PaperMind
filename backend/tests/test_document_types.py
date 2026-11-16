"""Dokumenttypen: Anlage in Paperless und Abruf über die eigene API."""

import json

import httpx
from fastapi.testclient import TestClient

from app.document_types import DEFAULT_DOCUMENT_TYPE, DOCUMENT_TYPES
from app.main import create_app
from tests.conftest import TYPE_IDS, paginated


class FakeTypeStore:
    """Merkt sich angelegte Typen wie Paperless und zählt die Anlagen."""

    def __init__(self, initial: list[str] | None = None) -> None:
        self.types = [{"id": index + 1, "name": name} for index, name in enumerate(initial or [])]
        self.created: list[str] = []

    def attach(self, router) -> None:
        router.get("/api/document_types/").mock(side_effect=self._list)
        router.post("/api/document_types/").mock(side_effect=self._create)

    def _list(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=paginated(self.types))

    def _create(self, request: httpx.Request) -> httpx.Response:
        name = json.loads(request.content)["name"]
        entry = {"id": len(self.types) + 1, "name": name}
        self.types.append(entry)
        self.created.append(name)
        return httpx.Response(201, json=entry)


def test_start_legt_fehlende_typen_an(settings, paperless_mock):
    store = FakeTypeStore(initial=["Bescheid"])
    store.attach(paperless_mock)

    with TestClient(create_app(settings)) as client:
        body = client.get("/api/document-types").json()

    assert store.created == list(DOCUMENT_TYPES)
    assert body["default_type"] == DEFAULT_DOCUMENT_TYPE
    assert [entry["name"] for entry in body["types"]] == list(DOCUMENT_TYPES)
    assert all(isinstance(entry["paperless_id"], int) for entry in body["types"])
    # Der fremde Typ „Bescheid“ bleibt unberührt und taucht nicht in der Auswahl auf
    assert "Bescheid" in [entry["name"] for entry in store.types]


def test_typen_anlage_ist_idempotent(settings, paperless_mock):
    store = FakeTypeStore()
    store.attach(paperless_mock)

    # Zwei Starts hintereinander gegen dieselbe Paperless-Instanz
    with TestClient(create_app(settings)):
        pass
    with TestClient(create_app(settings)) as client:
        # Zusätzlich ein erneuter Abgleich im laufenden Betrieb
        created_again = client.portal.call(client.app.state.type_registry.sync)

    assert created_again == []
    assert store.created == list(DOCUMENT_TYPES)
    assert len(store.types) == len(DOCUMENT_TYPES)


def test_vorhandene_typen_werden_unabhaengig_von_der_schreibweise_erkannt(settings, paperless_mock):
    store = FakeTypeStore(initial=["rechnung", "VERTRAG"])
    store.attach(paperless_mock)

    with TestClient(create_app(settings)) as client:
        types = {entry["name"]: entry["paperless_id"] for entry in client.get("/api/document-types").json()["types"]}

    assert "Rechnung" not in store.created
    assert "Vertrag" not in store.created
    assert types["Rechnung"] == 1
    assert types["Vertrag"] == 2


def test_backend_startet_ohne_paperless_und_holt_abgleich_nach(settings, paperless_mock):
    route = paperless_mock.get("/api/document_types/").mock(side_effect=httpx.ConnectError("aus"))

    with TestClient(create_app(settings)) as client:
        offline = client.get("/api/document-types")
        assert offline.status_code == 200
        assert [entry["name"] for entry in offline.json()["types"]] == list(DOCUMENT_TYPES)
        assert all(entry["paperless_id"] is None for entry in offline.json()["types"])

        # Paperless kommt zurück
        route.mock(
            return_value=httpx.Response(
                200, json=paginated([{"id": i, "name": n} for n, i in TYPE_IDS.items()])
            )
        )
        online = client.get("/api/document-types").json()

    assert {entry["name"]: entry["paperless_id"] for entry in online["types"]} == TYPE_IDS
