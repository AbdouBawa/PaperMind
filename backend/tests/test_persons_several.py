"""Briefe an mehrere Personen (W05): zerlegen, zuordnen, nachfragen, merken, zusammenführen, löschen."""

import pytest

from app.db.repositories.changes import ChangeRepository
from app.db.repositories.persons import PersonRepository
from app.features.extraction.fields import FieldSpec
from app.features.extraction.result import SAFE, PageText, build_field
from app.features.persons.recipients import parse_recipient
from app.features.persons.service import PersonService
from app.features.records.paperless_sync import join_names
from app.features.records.service import RecordService

ERIKA, MAX, LENA = "Erika Mustermann", "Max Mustermann", "Lena Mustermann"


def readable(raw):
    """Namen im Empfänger. Mit „?“, wo es mehr als eine Deutung gibt."""
    return [person.name.display + ("" if person.clear else "?") for person in parse_recipient(raw).people]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Erika und Max Mustermann", [ERIKA, MAX]),
        ("Eheleute Erika & Max Mustermann", [ERIKA, MAX]),
        ("ERIKA UND MAX MUSTERMANN, Musterweg 1", [ERIKA, MAX]),
        ("Erika und Max Mustermann Musterweg 1 12345 Musterstadt", [ERIKA, MAX]),
        ("Herrn und Frau\nErika und Max Mustermann\nMusterweg 1", [ERIKA, MAX]),
        ("Frau Erika Mustermann\nHerrn Max Mustermann\nMusterweg 1", [ERIKA, MAX]),
        ("Erika Mustermann, Max Mustermann und Lena Mustermann", [ERIKA, MAX, LENA]),
        ("Mustermann, Erika und Mustermann, Max", [ERIKA, MAX]),
        ("Herr Max Mustermann und Frau Erika Beispiel", [MAX, "Erika Beispiel"]),
        ("Erika und Max von der Heide", ["Erika von der Heide", "Max von der Heide"]),
        # Zwei Deutungen: Vorname oder Nachname, Aufzählung oder „Nachname, Vorname“
        ("Anna Maria und Max Mustermann", ["Anna Maria?", MAX]),
        ("Erika und Max Müller Beispiel", ["Erika Beispiel?", "Max Müller Beispiel"]),
        ("Mustermann, Erika und Max", [ERIKA, f"{MAX}?"]),
        ("Erika, Max und Lena Mustermann", [f"{ERIKA}?", f"{MAX}?", LENA]),
        ("Herrn Max und Frau Erika Mustermann", [MAX, ERIKA]),
        ("Frau Erika und Herrn Max Mustermann\nMusterweg 1", [ERIKA, MAX]),
        ("Erika u. Max Mustermann", [ERIKA, MAX]),
        ("Erika sowie Max Mustermann", [ERIKA, MAX]),
        ("Erika Mustermann\nMax Mustermann\nMusterweg 1", [ERIKA, MAX]),
        ("Eheleute Erika und Max Stahl", ["Erika Stahl", "Max Stahl"]),
        ("Erika Mustermann, Max", [f"{ERIKA}?", f"{MAX}?"]),
        ("Erika, Max Mustermann", [f"{ERIKA}?", f"{MAX}?"]),
        ("Erika Mustermann\nMax Beispiel", [f"{ERIKA}?", "Max Beispiel"]),
        # Kein bekannter Vorname: „Meier und Schulze Bau“ sähe genauso aus
        ("Swantje und Ole Petersen", ["Swantje Petersen?", "Ole Petersen"]),
        # „Herr Mustermann“ und „Herr Martin“ sind keine Vornamen
        ("Herr Martin und Frau Erika Beispiel", ["Martin", "Erika Beispiel"]),
        ("Herr Mustermann und Frau Erika Beispiel", ["Mustermann", "Erika Beispiel"]),
    ],
)
def test_mehrere_namen_werden_getrennt(raw, expected):
    recipient = parse_recipient(raw)
    assert (readable(raw), recipient.several, recipient.household) == (expected, True, None)


@pytest.mark.parametrize(
    ("raw", "display"),
    [
        # „U.“ ist eine Initiale, kein „und“
        ("Frau U. Mustermann", "U. Mustermann"),
        ("Herrn U. Beispiel", "U. Beispiel"),
        ("Frau Dr. U. Mustermann", "U. Mustermann"),
        ("Erika U. Mustermann", "Erika U. Mustermann"),
        # Die zweite Zeile ist die Anschrift
        ("Erika Mustermann\nFrau-Holle-Weg 3\n12345 Ort", ERIKA),
        ("Erika Mustermann\nHerrn-Berg 2", ERIKA),
        ("Erika Mustermann\nFrau Dr. Beispiel Allee 4", ERIKA),
        ("Erika Mustermann\nU. Hausnummer 3", ERIKA),
        ("Erika Mustermann\nKarl Marx Allee 4", ERIKA),
        ("Mustermann, Erika, Köln", ERIKA),
    ],
)
def test_einer_bleibt_einer(raw, display):
    recipient = parse_recipient(raw)
    assert (recipient.several, readable(raw)) == (False, [display])


@pytest.mark.parametrize("raw", ["frau u. mustermann", "ERIKA U. MAX MUSTERMANN", "Erika bzw. Max Mustermann"])
def test_unlesbares_bindewort_ergibt_keine_namen(raw):
    assert parse_recipient(raw) is None


@pytest.mark.parametrize(
    ("raw", "key"),
    [
        ("Familie Mustermann", "familie:mustermann"),
        ("An die Familie\nMustermann\nMusterweg 1", "familie:mustermann"),
        ("Fam. Mustermann", "familie:mustermann"),
        ("Herr und Frau Mustermann", "eheleute:mustermann"),
        ("Eheleute Mustermann", "eheleute:mustermann"),
        ("Max Mustermann und Familie", "familie:max mustermann"),
        ("Familie Max Mustermann", "familie:max mustermann"),
        ("Max Mustermann und Frau", "eheleute:max mustermann"),
    ],
)
def test_haushalt_hat_eine_eigene_schreibweise(raw, key):
    assert parse_recipient(raw).key == key


@pytest.mark.parametrize(
    "raw",
    [
        "Müller & Co. KG",
        "Müller & Co.",
        "Schmidt und Partner",
        "Schmidt und Partner Rechtsanwälte",
        "Müller & Söhne",
        "Meier und Kollegen",
        "Bad und Heizung Müller",
        "Haus und Grund Musterstadt",
        "Erika und Max Mustermann GbR",
        "Familienkasse Musterstadt",
        "Peek & Cloppenburg",
        "Meier und Schulze Bau",
        "Müller und Schmidt Elektro",
        "Schmidt und Weber Elektrotechnik",
        "Schmidt und Weber Physiotherapie",
        "Schmidt und Weber Apotheke",
        "Schmidt und Weber Bedachungen",
        "Martin und Werner Bau",
        "Meier Bau und Schulze Bau",
    ],
)
def test_firmen_mit_und_ergeben_keine_personen(client, add_letter, raw):
    assert person_of(client, add_letter(raw))["status"] == "unklar"
    assert ids(client) == {}


def ids(client):
    return {person["name"]: person["id"] for person in client.get("/api/persons").json()}


def counts(client):
    return {person["name"]: person["documents"] for person in client.get("/api/persons").json()}


def person_of(client, upload_id):
    return client.get(f"/api/uploads/{upload_id}/person").json()


def owners(client, upload_id):
    return [person["name"] for person in person_of(client, upload_id)["persons"]]


def choose(client, upload_id, *names, **extra):
    known = ids(client)
    body = {"person_ids": [known[name] for name in names], **extra}
    response = client.put(f"/api/uploads/{upload_id}/person", json=body)
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------- Zuordnen


def test_ausgeschriebene_namen_ergeben_mehrere_personen(client, add_letter):
    letter = add_letter("Erika und Max Mustermann")
    assert owners(client, letter) == [ERIKA, MAX]
    assert (person_of(client, letter)["status"], person_of(client, letter)["needs_review"]) == ("zugeordnet", False)
    add_letter("Frau Erika Mustermann")
    assert owners(client, add_letter("MUSTERMANN, ERIKA UND MAX")) == [ERIKA, MAX]
    assert counts(client) == {ERIKA: 3, MAX: 2}


def test_alle_oder_keiner(client, add_letter):
    """Ist ein Name unklar, wird auch der klare weder zugeordnet noch angelegt."""
    add_letter("Max Moritz Mustermann")
    unclear = add_letter("Erika und Max Mustermann")
    assert (person_of(client, unclear)["status"], owners(client, unclear)) == ("unklar", [])
    assert list(ids(client)) == ["Max Moritz Mustermann"]


@pytest.mark.parametrize("raw", ["E. und M. Mustermann", "Erika und M. Mustermann", "Herr und Frau M. Mustermann"])
def test_initiale_fuehrt_immer_zur_rueckfrage(client, add_letter, raw):
    add_letter("Erika und Max Mustermann")
    first = add_letter(raw)
    question = person_of(client, first)
    assert (question["status"], question["several"], question["remembered"]) == ("unklar", True, False)
    choose(client, first, ERIKA, MAX)
    # „M.“ kann beim nächsten Brief Moritz sein
    assert person_of(client, add_letter(raw))["status"] == "unklar"
    assert list(ids(client)) == [ERIKA, MAX]


def test_mehrdeutiges_wird_einmal_gefragt(client, add_letter):
    letter = add_letter("Erika Beispiel und Max Mustermann")
    assert (person_of(client, letter)["status"], ids(client)) == ("unklar", {})
    for name in ("Erika Beispiel", MAX):
        client.post("/api/persons", json={"name": name})
    # Beide sind jetzt bekannt, der nächste Brief ist klar
    assert owners(client, add_letter("Erika Beispiel und Max Mustermann")) == ["Erika Beispiel", MAX]


def test_initiale_u_landet_nicht_bei_erika(client, add_letter):
    """„Frau U. Mustermann“ ist Ulrike. Als „und“ gelesen, gingen ihre Briefe gemerkt an Erika."""
    add_letter(ERIKA)
    letter = add_letter("Frau U. Mustermann")
    question = person_of(client, letter)
    assert (question["status"], question["several"], question["preselected"]) == ("unklar", False, [])
    choose(client, letter, ERIKA)
    assert person_of(client, add_letter("Frau U. Mustermann"))["status"] == "unklar"


def test_mehrdeutiges_legt_auch_den_klaren_namen_nicht_an(client, add_letter):
    add_letter(MAX)
    letter = add_letter("Mustermann, Erika und Max")
    assert (person_of(client, letter)["status"], list(ids(client))) == ("unklar", [MAX])


def test_nachname_ohne_anrede_wird_nicht_zum_vornamen(client, add_letter):
    add_letter("Erika Schmidt")
    assert person_of(client, add_letter("Schmidt und Max Beispiel"))["status"] == "unklar"
    assert list(ids(client)) == ["Erika Schmidt"]


@pytest.mark.parametrize(
    ("address", "read", "certain"),
    [
        ("Erika und Max Mustermann\nMusterweg 1", "Erika und Max Mustermann", True),
        ("Herrn und Frau\nErika und Max Mustermann", "Herrn und Frau Erika und Max Mustermann", True),
        ("Frau Erika Mustermann\nHerrn Max Mustermann", "Frau Erika Mustermann, Herrn Max Mustermann", True),
        ("Familie\nMustermann", "Familie Mustermann", True),
        # Umformuliert steht es nicht so im Text: Dann wird gefragt
        ("Frau Erika Mustermann\nHerrn Max Mustermann", "Erika und Max Mustermann", False),
    ],
)
def test_empfaenger_ist_belegt_wenn_er_so_im_adressfeld_steht(address, read, certain):
    spec = FieldSpec("empfaenger", "Empfänger", "text", "")
    field = build_field(spec, read, [PageText(1, f"Stadtwerke Musterstadt\n{address}\nRechnung")])
    assert (field.konfidenz == SAFE) is certain


# ----------------------------------------------------------------- Familie


def test_familie_wird_nur_beim_ersten_mal_gefragt(client, add_letter):
    for name in (ERIKA, MAX, "Paul Beispiel"):
        add_letter(name)
    first, waiting = add_letter("Familie Mustermann"), add_letter("An die Familie\nMUSTERMANN\nMusterweg 1")
    known = ids(client)
    question = person_of(client, first)
    assert (question["status"], question["several"], question["needs_review"]) == ("unklar", True, True)
    assert (question["preselected"], question["remembered"]) == ([known[ERIKA], known[MAX]], True)
    assert [person["name"] for person in question["candidates"]] == [ERIKA, MAX]

    assert [person["name"] for person in choose(client, first, ERIKA, MAX)["persons"]] == [ERIKA, MAX]
    assert owners(client, waiting) == [ERIKA, MAX]
    assert owners(client, add_letter("Fam. Mustermann")) == [ERIKA, MAX]
    assert client.get("/api/review").json() == []
    assert counts(client) == {ERIKA: 4, MAX: 4, "Paul Beispiel": 1}


def test_familie_und_einzelperson_vermischen_sich_nicht(client, add_letter):
    add_letter(ERIKA)
    choose(client, add_letter("Familie Mustermann"), ERIKA)
    # Auch umgekehrt: „Herr Mustermann“ ist jedes Mal eine Frage, „Eheleute“ eine eigene
    for raw in ("Herr Mustermann", "Eheleute Mustermann", "Familie Max Mustermann"):
        assert person_of(client, add_letter(raw))["status"] == "unklar"
    assert client.post("/api/persons", json={"name": "Mustermann"}).status_code == 201
    assert owners(client, add_letter("Herr Mustermann")) == ["Mustermann"]
    assert owners(client, add_letter("Familie Mustermann")) == [ERIKA]
    assert client.post("/api/persons", json={"name": "Familie Beispiel"}).status_code == 422


def test_ohne_person_wird_nicht_gemerkt(client, add_letter):
    choose(client, add_letter("Familie Mustermann"))
    assert person_of(client, add_letter("Familie Mustermann"))["status"] == "unklar"


def test_spaetere_korrektur_aendert_die_gemerkte_antwort_nicht(client, add_letter):
    add_letter("Erika und Max Mustermann")
    letter = add_letter("Familie Mustermann")
    choose(client, letter, ERIKA, MAX)
    choose(client, letter, ERIKA)
    assert owners(client, add_letter("Familie Mustermann")) == [ERIKA, MAX]


# ------------------------------------------------- Einzeln ändern, Verlauf


def test_personen_einzeln_entfernen_ergaenzen_und_zuruecknehmen(client, add_letter):
    letter = add_letter("Erika und Max Mustermann")
    assert [person["name"] for person in choose(client, letter, ERIKA)["persons"]] == [ERIKA]
    assert [person["name"] for person in choose(client, letter, ERIKA, new_name=LENA)["persons"]] == [ERIKA, LENA]
    with client.app.state.session_factory() as session:
        history = ChangeRepository(session).history(letter)
        assert [(entry.old_value, entry.new_value) for entry in history] == [
            (ERIKA, f"{ERIKA}, {LENA}"),
            (f"{ERIKA}, {MAX}", ERIKA),
            (None, f"{ERIKA}, {MAX}"),
        ]
        RecordService(session).undo(history[0].id)
    assert owners(client, letter) == [ERIKA]


def test_unbekannte_person_und_altes_format_aendern_nichts(client, add_letter):
    letter = add_letter("Erika und Max Mustermann")
    url = f"/api/uploads/{letter}/person"
    assert client.put(url, json={"person_ids": [999], "new_name": LENA}).status_code == 404
    # Ein offener Browser-Tab von vor W05: lieber ein Fehler als still „ohne Person“
    assert client.put(url, json={"person_id": 1}).status_code == 422
    assert owners(client, letter) == [ERIKA, MAX]
    assert list(ids(client)) == [ERIKA, MAX]


# --------------------------------------------------------------- Verwalten


def test_zusammenfuehren_bei_gemeinsamen_dokumenten(client, add_letter):
    both = add_letter("Herr Max Mustermann und Frau Erika Beispiel")
    lena = add_letter("Lena und Max Mustermann")
    family = add_letter("Familie Mustermann")
    choose(client, family, MAX, "Erika Beispiel", LENA)
    known = ids(client)
    # Erika Beispiel ist in Wahrheit Lena: kein doppelter Eintrag, wo beide schon stehen
    merged = client.post(f"/api/persons/{known['Erika Beispiel']}/merge", json={"into": known[LENA]})
    assert merged.json() == {"id": known[LENA], "name": LENA, "documents": 3}
    assert [owners(client, letter) for letter in (both, lena, family)] == [[LENA, MAX]] * 3
    assert owners(client, add_letter("Familie Mustermann")) == [LENA, MAX]


def test_loeschen_laesst_die_anderen_stehen(client, add_letter):
    both, alone, family = add_letter("Erika und Max Mustermann"), add_letter(MAX), add_letter("Familie Mustermann")
    choose(client, family, ERIKA, MAX)
    known = ids(client)
    assert client.delete(f"/api/persons/{known[MAX]}").status_code == 409
    assert client.delete(f"/api/persons/{known[MAX]}?without_person=true").status_code == 204
    assert [owners(client, letter) for letter in (both, alone, family)] == [[ERIKA], [], [ERIKA]]
    assert [person_of(client, letter)["status"] for letter in (both, alone)] == ["zugeordnet", "ohne_angabe"]
    # Die Familie gibt es so nicht mehr, darum wird wieder gefragt
    assert person_of(client, add_letter("Familie Mustermann"))["status"] == "unklar"


def test_loeschen_mit_ersatz_der_schon_am_dokument_steht(client, add_letter):
    both = add_letter("Erika und Max Mustermann")
    known = ids(client)
    assert client.delete(f"/api/persons/{known[MAX]}?replacement_id={known[ERIKA]}").status_code == 204
    assert (owners(client, both), counts(client)) == ([ERIKA], {ERIKA: 1})


def test_nummer_einer_geloeschten_person_wird_nie_neu_vergeben(client, add_letter):
    letter = add_letter(ERIKA)
    choose(client, letter, new_name=MAX)
    choose(client, letter, ERIKA)
    old = ids(client)[MAX]
    client.delete(f"/api/persons/{old}")
    karl = client.post("/api/persons", json={"name": "Karl Beispiel"}).json()["id"]
    assert karl > old
    with client.app.state.session_factory() as session:
        newest = ChangeRepository(session).history(letter)[0].id
    # „Zurücknehmen“ nennt Max, eine veraltete Auswahl im Browser auch. Beides darf nicht Karl treffen
    assert client.post(f"/api/changes/{newest}/undo").status_code == 409
    assert client.put(f"/api/uploads/{letter}/person", json={"person_ids": [old]}).status_code == 404
    assert owners(client, letter) == [ERIKA]


def test_ohne_aenderung_am_dokument_entsteht_auch_keine_person(client, add_letter):
    """Steht die Person schon in Paperless, ändert die KI ohne Schalter nichts, auch keine Personenliste."""
    letter = add_letter(ERIKA)
    with client.app.state.session_factory() as session:
        PersonRepository(session).link(letter).mirrored = True
        session.commit()
        PersonService(session).assign(letter, "Max Beispiel", certain=True)
        session.commit()
    assert (owners(client, letter), list(ids(client))) == ([ERIKA], [ERIKA])
    assert person_of(client, letter)["read_name"] == ERIKA


# --------------------------------------------------------------- Paperless


def test_namen_fuer_paperless_brechen_nie_mitten_im_namen_ab():
    assert join_names([ERIKA, MAX], 128) == "Erika Mustermann, Max Mustermann"
    assert join_names([ERIKA, MAX, LENA], 40) == "Erika Mustermann, Max Mustermann u. a."
    assert join_names([ERIKA, MAX], 25) == "Erika Mustermann u. a."
