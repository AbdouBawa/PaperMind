"""Personen (F14): Namen vergleichen, zuordnen, zusammenführen, löschen."""

import pytest

from app.db.models import ExtractionStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.features.persons.names import Match, compare, parse_name
from app.features.persons.service import PersonService


def match(a, b):
    return compare(parse_name(a), parse_name(b))


@pytest.mark.parametrize(
    ("raw", "display"),
    [
        ("Frau Erika Mustermann", "Erika Mustermann"),
        ("MUSTERMANN, ERIKA", "Erika Mustermann"),
        ("Herrn\nDr. Max von der Heide\nMusterweg 1", "Max von der Heide"),
        ("Erika Mustermann, Musterweg 1", "Erika Mustermann"),
        ("Frau E. Mustermann", "E. Mustermann"),
        # So liefert das Modell den Empfänger oft: Anschrift in derselben Zeile
        ("MUSTERMANN, ERIKA Musterweg 1 12345 Musterstadt", "Erika Mustermann"),
        ("Frau Erika Mustermann Musterstr. 12a", "Erika Mustermann"),
        ("Erika Maria Mustermann, Musterweg 1", "Erika Maria Mustermann"),
        ("Erika Mustermann geb. Beispiel", "Erika Mustermann"),
    ],
)
def test_empfaenger_wird_zerlegt(raw, display):
    assert parse_name(raw).display == display


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "Frau",
        "Muster GmbH",
        "Erika und Max Mustermann",
        "Max Mustermann Lange Straße 1",
        "Kunde 4711",
        "Max Muster 12",
        "Erika & Max Mustermann",
        "Erika Mustermann c/o Schmidt",
        "Max Mustermann jun.",
        "Finanzamt Musterstadt",
        "Stadtwerke Musterstadt",
        "Deutsche Rentenversicherung",
    ],
)
def test_kein_einzelner_mensch(raw):
    assert parse_name(raw) is None


def test_namen_vergleichen():
    assert match("Jörg Müller", "MUELLER, JOERG") is Match.SAME
    assert match("Erika Mustermann", "E. Mustermann") is Match.MAYBE
    assert match("Erika Maria Mustermann", "Mustermann Erika") is Match.MAYBE
    assert match("Erika Mustermann", "Erika Mustermarm") is Match.MAYBE
    assert match("Erika Müller-Beispiel", "Erika Müller") is Match.MAYBE
    assert match("Erika Mustermann", "Max Mustermann") is Match.DIFFERENT
    assert match("Erika Mustermann", "M. Mustermann") is Match.DIFFERENT


@pytest.fixture
def add(client):
    """Legt ein ausgewertetes Dokument mit diesem Empfänger an, Rückgabe ist die Upload-ID."""

    def _add(recipient, certain=True):
        with client.app.state.session_factory() as session:
            upload = UploadRepository(session).create(filename="brief.pdf", chosen_type="Rechnung")
            ExtractionRepository(session).set(
                upload.id, ExtractionStatus.DONE, doc_type="Rechnung", result_json='{"fields": []}'
            )
            PersonService(session).assign(upload.id, recipient, certain=certain)
            return upload.id

    return _add


def names(client):
    return {p["name"]: p["documents"] for p in client.get("/api/persons").json()}


def person_of(client, upload_id):
    return client.get(f"/api/uploads/{upload_id}/person").json()


def test_drei_schreibweisen_ergeben_eine_person_und_eine_rueckfrage(client, add):
    add("Erika Mustermann")
    add("MUSTERMANN, ERIKA")
    unclear = add("Frau E. Mustermann")
    assert names(client) == {"Erika Mustermann": 2}
    question = person_of(client, unclear)
    assert question["status"] == "unklar"
    assert [c["name"] for c in question["candidates"]] == ["Erika Mustermann"]
    # Die Prüfliste stellt die Frage
    assert client.get("/api/review").json()[0]["person"] == question


def test_antwort_gilt_auch_fuer_wartende_dokumente_mit_demselben_namen(client, add):
    add("Erika Mustermann")
    first, second = add("Erika Maria Mustermann"), add("MUSTERMANN, ERIKA MARIA")
    erika = client.get("/api/persons").json()[0]["id"]
    answer = client.put(f"/api/uploads/{first}/person", json={"person_id": erika})
    assert answer.json()["status"] == "zugeordnet"
    assert person_of(client, second)["person"]["id"] == erika
    assert person_of(client, add("Frau Erika Maria Mustermann"))["person"]["id"] == erika


def test_initiale_und_nachname_werden_jedes_mal_gefragt(client, add):
    """„E. Mustermann“ kann beim nächsten Brief Emil sein, „Herr Mustermann“ nicht dieselbe Person wie „Frau“."""
    add("Erika Mustermann")
    erika = client.get("/api/persons").json()[0]["id"]
    for first, following in (("E. Mustermann", "Mustermann, E."), ("Frau Mustermann", "Herr Mustermann")):
        client.put(f"/api/uploads/{add(first)}/person", json={"person_id": erika})
        assert person_of(client, add(following))["status"] == "unklar"


def test_korrektur_eines_dokuments_lenkt_spaetere_briefe_nicht_um(client, add):
    add("Erika Mustermann")
    letter = add("Max Beispiel")
    ids = {p["name"]: p["id"] for p in client.get("/api/persons").json()}
    client.put(f"/api/uploads/{letter}/person", json={"person_id": ids["Erika Mustermann"]})
    assert person_of(client, add("Max Beispiel"))["person"]["name"] == "Max Beispiel"


def test_initiale_allein_legt_keine_person_an(client, add):
    assert person_of(client, add("E. Mustermann"))["status"] == "unklar"
    assert person_of(client, add("Erika Mustermann", certain=False))["status"] == "unklar"
    assert names(client) == {}


def test_ohne_empfaenger_ohne_angabe(client, add):
    link = person_of(client, add(None))
    assert (link["status"], link["needs_review"]) == ("ohne_angabe", True)


def test_neue_person_aus_der_rueckfrage(client, add):
    upload = add("E. Mustermann")
    answer = client.put(f"/api/uploads/{upload}/person", json={"new_name": "Emil Mustermann"})
    assert answer.json()["person"]["name"] == "Emil Mustermann"
    assert client.put(f"/api/uploads/{upload}/person", json={"new_name": "Muster GmbH"}).status_code == 422
    assert client.put("/api/uploads/999/person", json={"person_id": None}).status_code == 404


def test_entscheidung_des_menschen_bleibt_bei_neuer_auswertung(client, add):
    upload = add("Erika Mustermann")
    client.put(f"/api/uploads/{upload}/person", json={"person_id": None})
    with client.app.state.session_factory() as session:
        PersonService(session).assign(upload, "Erika Mustermann", certain=True)
    link = person_of(client, upload)
    assert (link["status"], link["needs_review"]) == ("ohne_angabe", False)


def test_zusammenfuehren_verschiebt_dokumente_und_merkt_die_schreibweise(client, add):
    add("Erika Mustermann")
    add("Erika Beispiel")
    ids = {p["name"]: p["id"] for p in client.get("/api/persons").json()}
    merged = client.post(f"/api/persons/{ids['Erika Beispiel']}/merge", json={"into": ids["Erika Mustermann"]})
    assert merged.json() == {"id": ids["Erika Mustermann"], "name": "Erika Mustermann", "documents": 2}
    add("Beispiel, Erika")
    assert names(client) == {"Erika Mustermann": 3}
    assert client.post(f"/api/persons/{ids['Erika Mustermann']}/merge", json={"into": 1}).status_code == 422


def test_loeschen_nur_mit_ersatz_oder_bestaetigung(client, add):
    erika_doc, max_doc = add("Erika Mustermann"), add("Max Beispiel")
    ids = {p["name"]: p["id"] for p in client.get("/api/persons").json()}
    erika, max_ = ids["Erika Mustermann"], ids["Max Beispiel"]
    blocked = client.delete(f"/api/persons/{erika}")
    assert (blocked.status_code, blocked.json()["code"]) == (409, "person_has_documents")
    assert client.delete(f"/api/persons/{erika}?replacement_id={max_}").status_code == 204
    assert person_of(client, erika_doc)["person"]["id"] == max_
    assert client.delete(f"/api/persons/{max_}?without_person=true").status_code == 204
    assert person_of(client, max_doc)["status"] == "ohne_angabe"


def test_umbenennen_behaelt_die_alte_schreibweise(client, add):
    add("Erika Mustermann")
    person = client.get("/api/persons").json()[0]["id"]
    assert client.patch(f"/api/persons/{person}", json={"name": "Erika Beispiel"}).json()["name"] == "Erika Beispiel"
    add("Erika Mustermann")
    assert names(client) == {"Erika Beispiel": 2}
    other = client.post("/api/persons", json={"name": "Max Mustermann"}).json()["id"]
    assert client.patch(f"/api/persons/{other}", json={"name": "ERIKA BEISPIEL"}).status_code == 409


def test_altbestand_bekommt_beim_start_angaben_und_person(client):
    with client.app.state.session_factory() as session:
        upload = UploadRepository(session).create(filename="alt.pdf", chosen_type="Rechnung")
        ExtractionRepository(session).set(
            upload.id,
            ExtractionStatus.DONE,
            doc_type="Rechnung",
            result_json='{"fields": [{"key": "empfaenger", "label": "Empfänger", "wert": "Erika Mustermann",'
            ' "konfidenz": 0.95, "quelle": "Seite 1"}]}',
        )
    assert client.app.state.extraction_service.apply_missing_records() == 1
    assert client.app.state.extraction_service.apply_missing_records() == 0
    assert person_of(client, upload.id)["person"]["name"] == "Erika Mustermann"
