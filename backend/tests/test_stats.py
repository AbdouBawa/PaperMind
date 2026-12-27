"""Kennzahlen für das Dashboard."""

from datetime import date, timedelta

import httpx

from tests.test_uploads import PDF_BYTES, mock_post_document, post_upload

TODAY = date.today()


def add_task(client, days_from_today=None, done=False):
    payload = {"description": "Aufgabe"}
    if days_from_today is not None:
        payload["due_date"] = str(TODAY + timedelta(days=days_from_today))
    task = client.post("/api/tasks", json=payload).json()
    if done:
        client.patch(f"/api/tasks/{task['id']}", json={"status": "erledigt"})


def mock_document_count(paperless_mock, count):
    return paperless_mock.get("/api/documents/").respond(200, json={"count": count, "results": []})


def test_leere_installation_hat_nullwerte(client, paperless_mock):
    mock_document_count(paperless_mock, 0)

    assert client.get("/api/stats").json() == {
        "documents_total": 0,
        "uploads_last_7_days": 0,
        "tasks_open": 0,
        "tasks_overdue": 0,
        "tasks_due_this_week": 0,
        "tasks_done": 0,
    }


def test_kennzahlen_aus_echten_daten(client, paperless_mock):
    mock_document_count(paperless_mock, 4)
    mock_post_document(paperless_mock)
    post_upload(client, name="a.pdf")
    post_upload(client, name="b.pdf", content=PDF_BYTES + b"2")

    add_task(client, days_from_today=-3)  # überfällig
    add_task(client, days_from_today=-1)  # überfällig
    add_task(client, days_from_today=0)  # heute: diese Woche
    add_task(client, days_from_today=6)  # letzter Tag der Woche
    add_task(client, days_from_today=7)  # schon „später“
    add_task(client)  # ohne Frist
    add_task(client, days_from_today=-5, done=True)  # erledigt zählt nicht als überfällig
    add_task(client, done=True)

    assert client.get("/api/stats").json() == {
        "documents_total": 4,
        "uploads_last_7_days": 2,
        "tasks_open": 6,
        "tasks_overdue": 2,
        "tasks_due_this_week": 2,
        "tasks_done": 2,
    }


def test_kennzahlen_ohne_paperless(client, paperless_mock):
    paperless_mock.get("/api/documents/").mock(side_effect=httpx.ConnectError("aus"))
    add_task(client, days_from_today=-1)

    response = client.get("/api/stats")

    assert response.status_code == 200
    assert response.json()["documents_total"] is None
    assert response.json()["tasks_overdue"] == 1
