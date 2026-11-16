"""Aufgaben: Anlegen, Lesen, Ändern, Löschen und Filtern."""

from datetime import date, timedelta

TODAY = date.today()


def create_task(client, **fields) -> dict:
    payload = {"description": "Einspruch einlegen", **fields}
    response = client.post("/api/tasks", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_aufgabe_anlegen_mit_standardwerten(client):
    task = create_task(client)

    assert task["description"] == "Einspruch einlegen"
    assert task["status"] == "offen"
    assert task["priority"] == "mittel"
    assert task["source"] == "manuell"
    assert task["due_date"] is None
    assert task["paperless_doc_id"] is None
    assert task["created_at"].endswith("Z")


def test_aufgabe_anlegen_mit_allen_feldern(client):
    task = create_task(
        client, description="  Rechnung zahlen ", due_date="2026-12-01", priority="hoch", paperless_doc_id=4
    )

    assert task["description"] == "Rechnung zahlen"
    assert task["due_date"] == "2026-12-01"
    assert task["priority"] == "hoch"
    assert task["paperless_doc_id"] == 4


def test_ungueltige_aufgaben_werden_abgelehnt(client):
    assert client.post("/api/tasks", json={"description": "   "}).status_code == 422
    assert client.post("/api/tasks", json={}).status_code == 422
    assert client.post("/api/tasks", json={"description": "x", "priority": "dringend"}).status_code == 422
    assert client.post("/api/tasks", json={"description": "x", "due_date": "morgen"}).status_code == 422
    assert client.get("/api/tasks").json() == []


def test_liste_ist_nach_faelligkeit_sortiert_ohne_frist_zuletzt(client):
    create_task(client, description="ohne Frist")
    create_task(client, description="später", due_date=str(TODAY + timedelta(days=30)))
    create_task(client, description="bald", due_date=str(TODAY + timedelta(days=1)))

    descriptions = [task["description"] for task in client.get("/api/tasks").json()]

    assert descriptions == ["bald", "später", "ohne Frist"]


def test_filter_nach_status_frist_und_dokument(client):
    overdue = create_task(client, description="überfällig", due_date=str(TODAY - timedelta(days=2)))
    create_task(client, description="später", due_date=str(TODAY + timedelta(days=10)), paperless_doc_id=4)
    done = create_task(client, description="erledigt")
    client.patch(f"/api/tasks/{done['id']}", json={"status": "erledigt"})

    def names(**params):
        return [task["description"] for task in client.get("/api/tasks", params=params).json()]

    assert names(status="offen") == ["überfällig", "später"]
    assert names(status="erledigt") == ["erledigt"]
    assert names(due_before=str(TODAY)) == ["überfällig"]
    assert names(doc_id=4) == ["später"]
    assert names(status="offen", due_before=str(TODAY)) == [overdue["description"]]
    assert client.get("/api/tasks", params={"status": "vielleicht"}).status_code == 422


def test_aufgabe_aendern_und_abhaken(client):
    task = create_task(client, due_date="2026-12-01")

    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"description": "Neu formuliert", "priority": "niedrig", "status": "erledigt", "due_date": None},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "Neu formuliert"
    assert body["priority"] == "niedrig"
    assert body["status"] == "erledigt"
    assert body["due_date"] is None


def test_teilweise_aenderung_laesst_andere_felder_stehen(client):
    task = create_task(client, due_date="2026-12-01", priority="hoch")

    body = client.patch(f"/api/tasks/{task['id']}", json={"status": "erledigt"}).json()

    assert body["due_date"] == "2026-12-01"
    assert body["priority"] == "hoch"
    assert body["description"] == "Einspruch einlegen"


def test_leere_aenderung_wird_abgelehnt(client):
    task = create_task(client)

    assert client.patch(f"/api/tasks/{task['id']}", json={}).status_code == 422
    assert client.patch(f"/api/tasks/{task['id']}", json={"description": " "}).status_code == 422


def test_aufgabe_loeschen(client):
    task = create_task(client)

    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert client.get("/api/tasks").json() == []
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 404


def test_unbekannte_aufgabe_ergibt_404(client):
    response = client.patch("/api/tasks/999", json={"status": "erledigt"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Aufgabe 999 gibt es nicht.", "code": "not_found"}
