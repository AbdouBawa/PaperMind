"""Zustandsbericht: Backend läuft, Paperless erreichbar oder nicht."""

import httpx
import pytest

from app.errors import AppError
from tests.conftest import TEST_TOKEN


class FakeLmStudio:
    running = True

    def list_models(self):
        if not self.running:
            raise AppError("aus")
        return []


@pytest.fixture(autouse=True)
def lm_studio(client):
    client.app.state.model_manager = FakeLmStudio()
    return client.app.state.model_manager


def test_health_meldet_ob_die_ki_laeuft(client, paperless_mock, lm_studio):
    paperless_mock.get("/api/document_types/").mock(side_effect=httpx.ConnectError("abgelehnt"))
    assert client.get("/api/health").json()["ai"] == {"reachable": True}
    lm_studio.running = False
    response = client.get("/api/health")
    assert response.status_code == 200 and response.json()["ai"] == {"reachable": False}


def test_health_meldet_paperless_erreichbar(client, paperless_mock):
    route = paperless_mock.get("/api/document_types/").respond(
        200, json={"count": 0, "next": None, "results": []}, headers={"x-version": "3.4.2"}
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "paperless": {"reachable": True, "version": "3.4.2", "detail": None},
        "ai": {"reachable": True},
    }
    # Der Token wird als Kopfzeile mitgeschickt, nicht in der Adresse
    request = route.calls.last.request
    assert request.headers["Authorization"] == f"Token {TEST_TOKEN}"
    assert TEST_TOKEN not in str(request.url)


def test_health_bleibt_ok_wenn_paperless_nicht_erreichbar(client, paperless_mock):
    paperless_mock.get("/api/document_types/").mock(side_effect=httpx.ConnectError("abgelehnt"))

    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["paperless"]["reachable"] is False
    assert "nicht erreichbar" in body["paperless"]["detail"]


def test_health_meldet_abgelehnten_token(client, paperless_mock):
    paperless_mock.get("/api/document_types/").respond(401, json={"detail": "Invalid token."})

    body = client.get("/api/health").json()

    assert body["paperless"]["reachable"] is False
    assert "Token" in body["paperless"]["detail"]
    assert TEST_TOKEN not in str(body)
