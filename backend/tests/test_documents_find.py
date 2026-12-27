"""Dokumente finden (F12): Filter, Sortierung und Gruppen nach den Angaben, die in PaperMind gelten."""

import httpx
import pytest

from app.db.models import DocumentOwner, DocumentPerson, PersonLinkStatus, RecordField, UploadStatus
from app.db.repositories.persons import PersonRepository
from app.db.repositories.uploads import UploadRepository
from tests.conftest import TYPE_IDS, paginated


def document(doc_id, title, doc_type=None, correspondent=None, created="2026-01-01"):
    return {
        "id": doc_id,
        "title": title,
        "document_type": TYPE_IDS.get(doc_type),
        "correspondent": correspondent,
        "created": created,
        "added": f"2026-06-{doc_id:02}T09:00:00+02:00",
    }


@pytest.fixture
def archive(client, paperless_mock):
    """Sechs Dokumente. 1 bis 3 hat PaperMind gelesen, 4 bis 6 kennt nur Paperless."""
    paperless_mock.get("/api/correspondents/").respond(
        200, json=paginated([{"id": 5, "name": "STADTWERKE Musterstadt"}, {"id": 6, "name": "Ärztehaus"}])
    )
    paperless_mock.get("/api/documents/").respond(
        200,
        json=paginated(
            [
                document(1, "Strom", "Sonstiges", 6, "2026-12-27"),
                document(2, "Gas", "Rechnung"),
                document(3, "Brief"),
                document(4, "Wasser", "Rechnung", 5, "2026-03-20"),
                document(5, "Attest", "Arzt/Gesundheit", 6, "2026-03-02"),
                document(6, "Zettel", created=None),
            ]
        ),
    )
    with client.app.state.session_factory() as session:
        persons = PersonRepository(session)
        erika, max_ = persons.create("Erika Mustermann", set()).id, persons.create("Max Mustermann", set()).id
        read(session, 1, erika, typ="Rechnung", absender="Stadtwerke Musterstadt", dokumentdatum="2026-03-14")
        read(session, 2, max_, typ="Rechnung", absender=None)
        read(session, 3, absender="Stadtwerke Musterstadt", dokumentdatum="2026-02-01")
        session.commit()
    return {"erika": erika, "max": max_}


def read(session, document_id, *person_ids, failed=False, **values):
    upload = UploadRepository(session).create(filename="a.pdf", chosen_type="Rechnung")
    upload.paperless_doc_id = document_id
    upload.status = (UploadStatus.FAILED if failed else UploadStatus.DONE).value
    status = PersonLinkStatus.ASSIGNED if person_ids else PersonLinkStatus.UNCLEAR
    session.add(DocumentPerson(upload_id=upload.id, status=status.value))
    session.add_all(DocumentOwner(upload_id=upload.id, person_id=person_id) for person_id in person_ids)
    for position, (key, value) in enumerate(values.items()):
        session.add(RecordField(upload_id=upload.id, key=key, label=key, kind="text", position=position, value=value))


def ids(client, **params):
    response = client.get("/api/documents", params={"sort": "added", **params})
    assert response.status_code == 200, response.text
    return [row["id"] for row in response.json()["results"]]


def test_filter_nach_person_auch_ohne_angabe(client, archive):
    assert ids(client, person_id=archive["erika"]) == [1]
    # Unklare Zuordnung (3) und nie gelesene Dokumente (4 bis 6)
    assert ids(client, without_person=True) == [3, 4, 5, 6]
    assert ids(client, person_id=999) == []


def test_absender_aus_papermind_gilt_vor_paperless(client, archive):
    # 1: PaperMind sagt Stadtwerke, Paperless Ärztehaus. 4: nur Paperless, andere Schreibung
    assert ids(client, sender="stadtwerke  musterstadt") == [1, 3, 4]
    assert ids(client, sender="Ärztehaus") == [5]
    assert ids(client, without_sender=True) == [2, 6]


def test_angezeigt_wird_wonach_gefiltert_wird(client, archive):
    row = client.get("/api/documents", params={"person_id": archive["erika"]}).json()["results"][0]

    assert row["correspondent"] == "Stadtwerke Musterstadt"
    assert row["document_type"] == "Rechnung" and row["document_type_id"] == TYPE_IDS["Rechnung"]
    assert row["created"] == "2026-03-14"


def test_typ_und_zeitraum_gelten_wie_in_papermind(client, archive):
    assert ids(client, type="Rechnung") == [1, 2, 4]
    assert ids(client, type="Sonstiges") == []
    assert ids(client, date_from="2026-03-01", date_to="2026-03-14") == [1, 5]


def test_alle_filter_zusammen(client, archive):
    wanted = {"type": "Rechnung", "sender": "Stadtwerke Musterstadt", "date_from": "2026-03-01"}
    assert ids(client, **wanted) == [1, 4]
    assert ids(client, **wanted, without_person=True) == [4]
    assert ids(client, **wanted, person_id=archive["max"]) == []


def test_sortierung_ohne_datum_am_ende(client, archive):
    assert ids(client, sort="-created") == [4, 1, 5, 3, 2, 6]
    assert ids(client, sort="created") == [2, 3, 5, 1, 4, 6]
    assert ids(client, sort="title") == [5, 3, 2, 1, 4, 6]


def test_gruppen_laufen_ueber_seiten_weiter(client, archive):
    def page(number):
        body = client.get(
            "/api/documents", params={"group": "type", "sort": "added", "page": number, "page_size": 2}
        ).json()
        return [row["id"] for row in body["results"]], [tuple(group.values()) for group in body["groups"]]

    # Reihenfolge wie in der Typliste, ohne Typ zuletzt. (Name, gesamt, auf dieser Seite, Fortsetzung)
    assert page(1) == ([1, 2], [("Rechnung", 3, 2, False)])
    assert page(2) == ([4, 5], [("Rechnung", 3, 1, True), ("Arzt/Gesundheit", 1, 1, False)])
    assert page(3) == ([3, 6], [(None, 2, 2, False)])


def test_gruppen_nach_person_und_monat(client, archive):
    def groups(**params):
        body = client.get("/api/documents", params=params).json()
        return [(group["value"], group["count"]) for group in body["groups"]]

    assert groups(group="person") == [("Erika Mustermann", 1), ("Max Mustermann", 1), (None, 4)]
    months = [("2026-03", 3), ("2026-02", 1), ("2026-01", 1)]
    assert groups(group="month") == [*months, (None, 1)]
    assert groups(group="month", sort="created") == [*reversed(months), (None, 1)]


@pytest.fixture
def shared(client, archive):
    """Dokument 4 gehört Erika und Max."""
    with client.app.state.session_factory() as session:
        read(session, 4, archive["erika"], archive["max"], typ="Rechnung")
        session.commit()
    return archive


def test_gemeinsames_dokument_steht_bei_jeder_person_und_nur_einmal_in_alle(client, shared):
    assert ids(client) == [1, 2, 3, 4, 5, 6]
    assert ids(client, person_id=shared["erika"]) == [1, 4]
    assert ids(client, person_id=shared["max"]) == [2, 4]
    assert ids(client, without_person=True) == [3, 5, 6]
    row = client.get("/api/documents", params={"person_id": shared["max"], "sort": "-added"}).json()["results"][0]
    assert row["persons"] == ["Erika Mustermann", "Max Mustermann"]


def test_gruppen_nach_person_blaettern_mit_gemeinsamem_dokument(client, shared):
    """Sechs Dokumente, sieben Zeilen: Die 4 steht unter Erika und unter Max."""
    rows, sizes = [], []
    for number in range(1, 5):
        query = {"group": "person", "sort": "added", "page": number, "page_size": 2}
        body = client.get("/api/documents", params=query).json()
        assert (body["count"], body["documents"]) == (7, 6)
        assert sum(group["on_page"] for group in body["groups"]) == len(body["results"])
        rows += [row["id"] for row in body["results"]]
        sizes += [(group["value"], group["count"], group["on_page"]) for group in body["groups"]]
    assert rows == [1, 4, 2, 4, 3, 5, 6]
    assert sizes == [("Erika Mustermann", 2, 2), ("Max Mustermann", 2, 2), (None, 3, 2), (None, 3, 1)]


def test_nach_person_gefiltert_gibt_es_nur_ihre_gruppe(client, shared):
    body = client.get("/api/documents", params={"group": "person", "person_id": shared["erika"]}).json()
    assert [(group["value"], group["count"]) for group in body["groups"]] == [("Erika Mustermann", 2)]
    assert (body["count"], body["documents"], len(body["results"])) == (2, 2, 2)


def test_absenderliste_fuehrt_schreibweisen_zusammen(client, archive):
    assert client.get("/api/documents/senders").json() == [
        {"name": "Ärztehaus", "documents": 1},
        {"name": "Stadtwerke Musterstadt", "documents": 3},
    ]


def test_abgelehnter_import_zaehlt_nicht(client, archive):
    with client.app.state.session_factory() as session:
        read(session, 4, archive["max"], failed=True, absender="Falsch")
        session.commit()

    assert ids(client, person_id=archive["max"]) == [2]
    assert ids(client, sender="Falsch") == []


def test_detail_zeigt_dieselben_angaben_wie_die_liste(client, archive, paperless_mock):
    paperless_mock.get("/api/documents/1/").respond(200, json=document(1, "Strom", "Sonstiges", 6, "2026-12-27"))

    body = client.get("/api/documents/1").json()

    assert (body["document_type"], body["correspondent"]) == ("Rechnung", "Stadtwerke Musterstadt")
    assert (body["created"], body["persons"]) == ("2026-03-14", ["Erika Mustermann"])


def test_absenderliste_meldet_ausfall_von_paperless(client, paperless_mock):
    paperless_mock.get("/api/documents/").mock(side_effect=httpx.ConnectError("aus"))

    assert client.get("/api/documents/senders").status_code == 503
