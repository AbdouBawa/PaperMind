"""Kiste und Blatt (F02): Zählung, Beidseitiges, Trennen, Verbinden, Ändern von Hand, Aufgaben und Chat."""

import pytest
from fastapi.testclient import TestClient

from app.db.models import Stack, Upload
from app.features.chat.documents import DocumentFinder
from app.features.uploads.file_validation import validate_file
from app.main import create_app
from app.places import dump_places, join, load_places, next_places, pick, place_text, spread, without_box
from tests.test_search_service import FakeEmbedder
from tests.test_splitting import (
    LETTER,
    OTHER,
    by_id,
    file_away,
    filed,
    make_client,
    mock_document,
    pdf_of,
    send,
    work,
)

__all__ = ["filed", "make_client"]


def place(client, upload_id):
    return client.get(f"/api/uploads/{upload_id}/place").json()["text"]


def accept(client, texts, name, **options):
    """Wie der Scan-Ordner, ohne auf ihn zu warten."""
    file = validate_file(name, pdf_of(*texts), 10**7)
    return client.app.state.intake.accept(file, **options).upload_id


@pytest.mark.parametrize(
    ("places", "text"),
    [
        ([], None),
        ([(2, 14)], "Kiste 2, Blatt 14"),
        ([(2, 47), (2, 47), (2, 48), (2, 49)], "Kiste 2, Blatt 47–49"),
        ([(1, 3), (1, 5), (1, 6)], "Kiste 1, Blatt 3, 5–6"),
        ([(1, 90), (2, 1)], "Kiste 1, Blatt 90; Kiste 2, Blatt 1"),
    ],
)
def test_text_des_ablageorts(places, text):
    assert place_text(dump_places(places)) == text


def test_beidseitig_zaehlt_zwei_seiten_als_ein_blatt():
    places = next_places(1, 10, 5, duplex=True)
    assert [sheet for _, sheet in places] == [11, 11, 12, 12, 13]
    # Die leere Rückseite (Seite 2) gehört nicht zum Dokument, das zweite beginnt trotzdem auf dem nächsten Blatt
    stored = dump_places(places)
    assert place_text(pick(stored, [1])) == "Kiste 1, Blatt 11"
    assert place_text(pick(stored, [3, 4, 5])) == "Kiste 1, Blatt 12–13"


def test_bereich_von_hand_verteilt_sich_auf_die_seiten():
    assert spread(1, 7, 8, 4) == [(1, 7), (1, 7), (1, 8), (1, 8)]
    assert spread(1, 7, 7, 1) == [(1, 7)]


def test_zwei_stapel_zaehlen_weiter_auch_nach_neustart(make_client, paperless_mock, settings, tmp_path):
    settings.database_url = f"sqlite:///{tmp_path / 'kisten.db'}"
    client = make_client([LETTER, OTHER], "ja")
    assert client.get("/api/boxes").json() == []
    ohne = accept(client, [LETTER, LETTER], "ohne.pdf")
    assert client.post("/api/boxes").json() == {"number": 1, "active": True, "last_sheet": 0, "documents": 0}
    first = accept(client, [LETTER, OTHER], "a.pdf")
    again = accept(client, [OTHER, LETTER], "b.pdf")
    second = accept(client, [LETTER, OTHER, OTHER], "c.pdf", duplex=True)

    assert place(client, ohne) is None
    assert place(client, first) == "Kiste 1, Blatt 1–2"
    assert place(client, again) == "Kiste 1, Blatt 3–4"
    # Drei Seiten beidseitig sind zwei Blätter
    assert place(client, second) == "Kiste 1, Blatt 5–6"
    settings.read_after_upload = False
    restarted = create_app(client.app.state.settings, embedder=FakeEmbedder())
    client.__exit__(None, None, None)
    with TestClient(restarted) as after:
        assert place(after, accept(after, [OTHER, OTHER], "d.pdf")) == "Kiste 1, Blatt 7–8"


def test_neue_kiste_beginnt_bei_eins_und_loest_die_alte_ab(make_client, paperless_mock):
    client = make_client([LETTER], "ja")
    client.post("/api/boxes")
    accept(client, [LETTER, OTHER], "a.pdf")
    assert client.post("/api/boxes").json()["number"] == 2
    upload_id = accept(client, [OTHER], "b.pdf")
    assert place(client, upload_id) == "Kiste 2, Blatt 1"
    assert [(box["number"], box["active"]) for box in client.get("/api/boxes").json()] == [(1, False), (2, True)]
    # Pause: keine Kiste aktiv. Danach zählt die alte dort weiter, wo sie war
    assert client.patch("/api/boxes/2", json={"active": False}).json()["active"] is False
    assert place(client, accept(client, [OTHER, OTHER], "c.pdf")) is None
    client.patch("/api/boxes/1", json={"active": True})
    assert place(client, accept(client, [OTHER, LETTER], "d.pdf")) == "Kiste 1, Blatt 3–4"
    assert client.patch("/api/boxes/9", json={"active": True}).status_code == 404


def test_versehentlich_angelegte_kiste_laesst_sich_zuruecknehmen(make_client, paperless_mock):
    client = make_client([LETTER], "ja")
    client.post("/api/boxes")
    client.post("/api/boxes")
    assert client.delete("/api/boxes/2").status_code == 204
    # Die Kiste davor wird wieder gefüllt, die Nummer 2 ist wieder frei
    assert [(box["number"], box["active"]) for box in client.get("/api/boxes").json()] == [(1, True)]
    assert client.post("/api/boxes").json()["number"] == 2
    assert client.delete("/api/boxes/9").status_code == 404


def test_kiste_mit_dokumenten_loeschen_nur_bestaetigt(make_client, paperless_mock):
    client = make_client([LETTER, OTHER], "ja")
    client.post("/api/boxes")
    stack = send(client, [LETTER, OTHER])["id"]
    work(client)
    client.post("/api/boxes")
    kept = accept(client, [OTHER], "b.pdf")
    # Der geteilte Stapel zählt nicht mit, nur seine zwei Dokumente
    assert [box["documents"] for box in client.get("/api/boxes").json()] == [2, 1]
    assert client.delete("/api/boxes/1").status_code == 409
    assert place(client, stack + 1) == "Kiste 1, Blatt 1"

    assert client.delete("/api/boxes/1", params={"with_places": True}).status_code == 204
    assert [place(client, i) for i in (stack, stack + 1, stack + 2, kept)] == [None, None, None, "Kiste 2, Blatt 1"]
    assert [(box["number"], box["active"]) for box in client.get("/api/boxes").json()] == [(2, True)]


def test_loeschen_laesst_blaetter_in_anderen_kisten():
    stored = without_box(dump_places([(1, 90), None, (2, 1)]), 1)
    assert load_places(stored) == [None, None, (2, 1)]
    assert without_box(stored, 2) is None


def test_getrennte_dokumente_nehmen_ihre_blaetter_mit(make_client, paperless_mock):
    texts = [LETTER, OTHER]
    client = make_client(texts, "ja")
    client.post("/api/boxes")
    upload_id = send(client, texts)["id"]
    work(client)
    assert [place(client, upload_id + n) for n in (1, 2)] == ["Kiste 1, Blatt 1", "Kiste 1, Blatt 2"]
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 2


def test_korrektur_der_trennung_verschiebt_andere_nicht(filed, paperless_mock):
    client, upload_id = filed
    mock_document(paperless_mock, 50)
    client.post("/api/boxes")
    with client.app.state.session_factory() as session:
        session.get(Upload, upload_id).place = dump_places([(1, 5), (1, 6)])
        session.commit()
    other = accept(client, [OTHER], "danach.pdf")
    before = place(client, other)

    created = client.post(f"/api/stacks/{upload_id}/split", json={"starts": [2]}).json()["upload_ids"]
    work(client)
    assert [place(client, i) for i in created] == ["Kiste 1, Blatt 5", "Kiste 1, Blatt 6"]
    for number, child_id in enumerate(created, start=60):
        file_away(client, child_id, number)
        mock_document(paperless_mock, number)
    [merged] = client.post(f"/api/stacks/{created[0]}/merge", json={"with_upload_id": created[1]}).json()["upload_ids"]
    assert place(client, merged) == "Kiste 1, Blatt 5–6"
    assert place(client, other) == before


def test_ablageort_von_hand_aendern_und_entfernen(filed):
    client, upload_id = filed
    url = f"/api/uploads/{upload_id}/place"
    assert client.get(url).json()["text"] is None
    assert client.put(url, json={"box": 1, "first_sheet": 1}).status_code == 404
    client.post("/api/boxes")
    assert client.put(url, json={"box": 1}).status_code == 422
    assert client.put(url, json={"box": 1, "first_sheet": 4, "last_sheet": 2}).status_code == 422
    # Zwei Seiten passen nicht auf drei Blätter
    assert client.put(url, json={"box": 1, "first_sheet": 4, "last_sheet": 6}).status_code == 422
    body = client.put(url, json={"box": 1, "first_sheet": 4, "last_sheet": 5}).json()
    assert body == {"text": "Kiste 1, Blatt 4–5", "box": 1, "first_sheet": 4, "last_sheet": 5}
    # Das Blatt wird später nicht noch einmal vergeben
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 5
    assert client.put(url, json={"box": None}).json()["text"] is None
    assert client.get("/api/uploads/999/place").status_code == 404


def test_ablageort_steht_an_aufgabe_und_in_den_quellen_des_chats(filed):
    client, upload_id = filed
    client.post("/api/boxes")
    client.put(f"/api/uploads/{upload_id}/place", json={"box": 1, "first_sheet": 7})
    client.post("/api/tasks", json={"description": "Zahlen", "paperless_doc_id": 50})
    client.post("/api/tasks", json={"description": "Ohne Papier"})
    assert {t["description"]: t["place"] for t in client.get("/api/tasks").json() if t["source"] == "manuell"} == {
        "Zahlen": "Kiste 1, Blatt 7",
        "Ohne Papier": None,
    }
    with client.app.state.session_factory() as session:
        info = DocumentFinder(session).info(upload_id)
        assert info is not None and info.place == "Kiste 1, Blatt 7"
        assert load_places(session.get(Upload, upload_id).place)[0] == (1, 7)
        assert session.get(Stack, upload_id) is not None


def test_duplikat_und_gescheitertes_verbrauchen_kein_blatt(make_client, paperless_mock):
    client = make_client([LETTER], "ja")
    client.post("/api/boxes")
    file = validate_file("a.pdf", pdf_of(LETTER), 10**7)
    first = client.app.state.intake.accept(file)
    assert client.app.state.intake.accept(file).duplicate
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 1
    assert by_id(client)[first.upload_id]["id"] == first.upload_id


def test_verbinden_mit_einem_dokument_ohne_ort_verschiebt_nichts():
    joined = join([(None, 2), (dump_places([(1, 5), (1, 6)]), 2)])
    assert place_text(joined) == "Kiste 1, Blatt 5–6"
    assert pick(joined, [1, 2]) is None
    assert place_text(pick(joined, [3, 4])) == "Kiste 1, Blatt 5–6"


def test_tippfehler_von_hand_verstellt_die_zaehlung_nicht(make_client, paperless_mock):
    client = make_client([LETTER], "ja")
    client.post("/api/boxes")
    accept(client, [LETTER], "a.pdf")
    second = accept(client, [OTHER], "b.pdf")
    url = f"/api/uploads/{second}/place"
    client.put(url, json={"box": 1, "first_sheet": 140})
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 140
    client.put(url, json={"box": 1, "first_sheet": 2})
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 2
    # Kein Papier dazu: Das nächste Dokument bekommt dieses Blatt
    client.put(url, json={"box": None})
    assert place(client, accept(client, [OTHER, LETTER], "c.pdf")) == "Kiste 1, Blatt 2–3"


def test_zusammengesetzter_ort_steht_nicht_als_bereich_im_formular(filed):
    client, upload_id = filed
    with client.app.state.session_factory() as session:
        session.get(Upload, upload_id).place = dump_places([(1, 1), (1, 3)])
        session.commit()
    body = client.get(f"/api/uploads/{upload_id}/place").json()
    assert body == {"text": "Kiste 1, Blatt 1, 3", "box": None, "first_sheet": None, "last_sheet": None}


def test_dieselbe_datei_nach_einem_fehler_behaelt_ihr_blatt(make_client, paperless_mock):
    client = make_client([LETTER], "ja")
    client.post("/api/boxes")
    file = validate_file("a.pdf", pdf_of(LETTER), 10**7)
    first = client.app.state.intake.accept(file).upload_id
    with client.app.state.session_factory() as session:
        session.get(Upload, first).status = "fehler"
        session.commit()
    second = client.app.state.intake.accept(file).upload_id
    assert second != first and place(client, second) == "Kiste 1, Blatt 1"
    assert client.get("/api/boxes").json()[0]["last_sheet"] == 1


def test_stapel_kommt_nicht_neu_wenn_seine_teile_verbunden_wurden(make_client, paperless_mock):
    client = make_client([LETTER, OTHER], "ja")
    upload_id = send(client, [LETTER, OTHER])["id"]
    work(client)
    for number, child_id in enumerate((upload_id + 1, upload_id + 2), start=60):
        file_away(client, child_id, number)
        mock_document(paperless_mock, number)
    client.post(f"/api/stacks/{upload_id + 1}/merge", json={"with_upload_id": upload_id + 2})
    for number in (60, 61):
        paperless_mock.get(f"/api/documents/{number}/").respond(404)
    assert client.portal.call(client.app.state.handover.forget_deleted, upload_id) is False
    assert by_id(client)[upload_id]["status"] == "getrennt"
