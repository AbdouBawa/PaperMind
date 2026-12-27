"""Angaben (F06): übernehmen, entscheiden, zurücknehmen und nach Paperless eintragen."""

import asyncio
import json

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.db.models import ExtractionStatus, UploadStatus
from app.db.repositories.changes import ChangeRepository
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import PaperlessUnreachableError, ProtectedDocumentError
from app.features.records.service import Finding, RecordService
from app.features.records.values import clean_sender, normalize
from app.paperless.client import PROTECTED_DOCUMENT_IDS, PaperlessClient
from tests.conftest import PAPERLESS_URL, TYPE_IDS, paginated

FIELDS = {"Person": 21, "Betrag": 22, "Zusammenfassung": 23}


def finding(key, value, confidence=0.95, kind="text"):
    return Finding(key=key, label=key.title(), kind=kind, value=value, confidence=confidence, reference="Seite 1")


def letter(sender="Stadtwerke Musterstadt", sender_confidence=0.95, date="2026-12-02", recipient="Erika Mustermann"):
    return [
        finding("titel", "Stromrechnung", 0.7, "worded"),
        finding("absender", sender, sender_confidence),
        finding("empfaenger", recipient),
        finding("dokumentdatum", date, 0.95 if date else 0, "date"),
        finding("gesamtbetrag", "170.12", 0.95, "amount"),
    ]


@pytest.fixture
def add(client):
    """Ausgewertetes Dokument mit Paperless-ID 50. ``write`` entspricht dem Schalter ``PAPERLESS_AUTO_WRITE``."""

    def _add(findings, *, write=False, doc_type="Rechnung", document_id=50, upload_id=None, backfill=False):
        with client.app.state.session_factory() as session:
            uploads = UploadRepository(session)
            upload = uploads.get(upload_id) if upload_id else uploads.create(filename="a.pdf", chosen_type="Rechnung")
            upload.paperless_doc_id, upload.status = document_id, UploadStatus.DONE.value
            ExtractionRepository(session).set(upload.id, ExtractionStatus.DONE, doc_type=doc_type, result_json="{}")
            RecordService(session).apply(upload, doc_type, findings, write=write, backfill=backfill)
            return upload.id

    return _add


@pytest.fixture
def paperless(paperless_mock):
    """Paperless mit einem Dokument, das sich Änderungen merkt."""
    document = {
        "id": 50,
        "title": "a",
        "correspondent": None,
        "document_type": TYPE_IDS["Rechnung"],
        "created": "2026-12-27",
        "custom_fields": [{"field": 9, "value": "fremd"}],
    }

    def patch(request):
        document.update(json.loads(request.content))
        return httpx.Response(200, json=document)

    paperless_mock.get("/api/documents/50/").mock(side_effect=lambda _: httpx.Response(200, json=document))
    paperless_mock.patch("/api/documents/50/").mock(side_effect=patch)
    paperless_mock.get("/api/correspondents/").respond(json=paginated([{"id": 5, "name": "STADTWERKE Musterstadt"}]))
    paperless_mock.post("/api/correspondents/").respond(201, json={"id": 6, "name": "Neu"})
    kinds = {"Person": "string", "Betrag": "monetary", "Zusammenfassung": "longtext"}
    known = [{"id": i, "name": n, "data_type": kinds[n]} for n, i in FIELDS.items()]
    paperless_mock.get("/api/custom_fields/").respond(json=paginated(known))
    return document


def flush(client):
    client.portal.call(client.app.state.paperless_sync.flush)


def record(client, upload_id):
    return client.get(f"/api/uploads/{upload_id}/record").json()


def value(client, upload_id, key):
    return next(f for f in record(client, upload_id)["fields"] if f["key"] == key)


def custom(document):
    return {entry["field"]: entry["value"] for entry in document["custom_fields"]}


# ------------------------------------------------------------------- Werte


def test_absender_ohne_anschrift():
    assert clean_sender("Stadt Musterstadt, Jugendamt, Rathausplatz 1, 12345 Musterstadt") == (
        "Stadt Musterstadt, Jugendamt"
    )
    assert clean_sender("1&1 Telecom GmbH, Elgendorfer Str. 57") == "1&1 Telecom GmbH"


@pytest.mark.parametrize(
    ("kind", "raw", "expected"),
    [
        ("date", "15.1.2027", "2027-01-15"),
        ("date", "2027-01-15", "2027-01-15"),
        ("amount", "1.234,56 €", "1234.56"),
        ("amount", "1.234", "1234.00"),
        ("amount", "170.12", "170.12"),
        ("text", "  Stadt   Musterstadt ", "Stadt Musterstadt"),
    ],
)
def test_eingaben_werden_vereinheitlicht(kind, raw, expected):
    assert normalize(kind, raw) == expected


# ------------------------------------------------------------- Entscheidungen


def test_sicheres_gilt_sofort_unsicheres_wartet_unter_pruefen(client, add):
    done = add(letter())
    assert record(client, done)["needs_review"] is False
    unsure = add(letter(sender="Stadtwerk", sender_confidence=0.5))
    assert [item["upload_id"] for item in client.get("/api/review").json()] == [unsure]
    field = value(client, unsure, "absender")
    assert (field["value"], field["proposal"], field["open"]) == (None, "Stadtwerk", True)

    client.put(f"/api/uploads/{unsure}/fields/absender", json={"value": "Stadtwerke Musterstadt"})
    assert client.get("/api/review").json() == []
    assert value(client, unsure, "absender")["value"] == "Stadtwerke Musterstadt"


def test_fehlt_nur_der_betrag_muss_niemand_pruefen(client, add):
    findings = [f for f in letter() if f.key != "gesamtbetrag"] + [finding("gesamtbetrag", None, 0, "amount")]
    assert record(client, add(findings))["needs_review"] is False
    assert record(client, add(letter(date=None)))["needs_review"] is True


def test_anderer_typ_als_gewaehlt_wird_gefragt(client, add):
    upload = add(letter(), doc_type="Mahnung")
    field = value(client, upload, "typ")
    assert (field["value"], field["proposal"], field["open"]) == ("Rechnung", "Mahnung", True)
    assert client.put(f"/api/uploads/{upload}/fields/typ", json={"value": "Quatsch"}).status_code == 422


def test_ki_ueberschreibt_nie_was_ein_mensch_gesetzt_hat(client, add):
    upload = add(letter())
    client.put(f"/api/uploads/{upload}/fields/absender", json={"value": "Richtig GmbH"})
    client.put(f"/api/uploads/{upload}/fields/gesamtbetrag", json={"value": None})
    add(letter(sender="Falsch GmbH"), upload_id=upload, write=True)
    assert value(client, upload, "absender")["value"] == "Richtig GmbH"
    assert value(client, upload, "gesamtbetrag")["value"] is None


def test_alles_stimmt_uebernimmt_nur_die_gezeigten_vorschlaege(client, add):
    unsure = [
        finding("absender", "Stadtwerke", 0.5),
        finding("dokumentdatum", None, 0, "date"),
        finding("gesamtbetrag", "170.12", 0.5, "amount"),
        finding("zahlungsziel", "Ende Januar", 0.5, "date"),
        finding("betreff", "Neu gelesen", 0.5),
    ]
    upload_id = add(unsure)
    shown = {"absender": "Stadtwerke", "gesamtbetrag": "170.12", "zahlungsziel": "Ende Januar", "betreff": "Alt"}
    body = client.post(f"/api/uploads/{upload_id}/accept", json={"values": shown}).json()
    fields = {field["key"]: field for field in body["fields"]}
    assert [fields[key]["open"] for key in ("absender", "gesamtbetrag")] == [False, False]
    assert (fields["absender"]["value"], fields["absender"]["source"]) == ("Stadtwerke", "mensch")
    # Nichts gefunden, kein lesbares Datum, seit dem Anzeigen geändert: bleibt offen
    assert all(fields[key]["open"] for key in ("dokumentdatum", "zahlungsziel", "betreff"))
    assert body["needs_review"] is True
    assert client.post("/api/uploads/999/accept", json={"values": {}}).status_code == 404


def test_verlauf_und_zuruecknehmen(client, add):
    upload = add(letter())
    client.put(f"/api/uploads/{upload}/fields/absender", json={"value": "Falsch GmbH"})
    newest = record(client, upload)["history"][0]
    assert (newest["old_value"], newest["new_value"], newest["source"]) == (
        "Stadtwerke Musterstadt",
        "Falsch GmbH",
        "mensch",
    )
    after = client.post(f"/api/changes/{newest['id']}/undo").json()
    field = next(f for f in after["fields"] if f["key"] == "absender")
    assert (field["value"], field["source"]) == ("Stadtwerke Musterstadt", "ki")
    # Nur die letzte Änderung einer Angabe lässt sich zurücknehmen
    assert client.post(f"/api/changes/{newest['id']}/undo").status_code == 409


def test_zurueckgenommener_ki_wert_kommt_nicht_wieder(client, add):
    upload = add(letter())
    entry = next(c for c in record(client, upload)["history"] if c["key"] == "absender")
    client.post(f"/api/changes/{entry['id']}/undo")
    add(letter(), upload_id=upload)
    assert value(client, upload, "absender")["value"] is None


# ----------------------------------------------------------------- Paperless


def test_mit_schalter_steht_alles_ohne_klick_in_paperless(client, add, paperless):
    upload = add(letter(), write=True)
    flush(client)
    assert (paperless["title"], paperless["correspondent"], paperless["created"]) == ("Stromrechnung", 5, "2026-12-02")
    # Fremde Felder bleiben stehen
    assert custom(paperless) == {9: "fremd", FIELDS["Person"]: "Erika Mustermann", FIELDS["Betrag"]: "EUR170.12"}
    assert record(client, upload)["sync"]["waiting"] == 0


def test_ohne_schalter_geht_erst_die_entscheidung_nach_paperless(client, add, paperless):
    upload = add(letter())
    flush(client)
    assert (paperless["title"], custom(paperless)) == ("a", {9: "fremd"})
    client.put(f"/api/uploads/{upload}/fields/gesamtbetrag", json={"value": "99,90"})
    flush(client)
    assert (paperless["title"], custom(paperless)[FIELDS["Betrag"]]) == ("a", "EUR99.90")
    client.post(f"/api/uploads/{upload}/confirm")
    flush(client)
    assert (paperless["title"], custom(paperless)[FIELDS["Person"]]) == ("Stromrechnung", "Erika Mustermann")


def test_zuruecknehmen_stellt_paperless_wieder_her(client, add, paperless):
    upload = add(letter())
    client.put(f"/api/uploads/{upload}/fields/dokumentdatum", json={"value": "01.02.2025"})
    client.put(f"/api/uploads/{upload}/person", json={"new_name": "Max Beispiel"})
    flush(client)
    assert (paperless["created"], custom(paperless)[FIELDS["Person"]]) == ("2025-02-01", "Max Beispiel")
    for key in ("dokumentdatum", "person"):
        entry = next(c for c in record(client, upload)["history"] if c["key"] == key)
        client.post(f"/api/changes/{entry['id']}/undo")
    flush(client)
    assert (paperless["created"], custom(paperless)) == ("2026-12-27", {9: "fremd"})
    assert record(client, upload)["person"]["persons"][0]["name"] == "Erika Mustermann"


def test_paperless_aus_wird_nachgeholt(client, add, paperless, paperless_mock):
    upload = add(letter())
    client.put(f"/api/uploads/{upload}/fields/dokumentdatum", json={"value": "2025-02-01"})
    route = paperless_mock.get("/api/documents/50/")
    route.mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(PaperlessUnreachableError):
        flush(client)
    sync = record(client, upload)["sync"]
    assert (sync["waiting"], "nicht erreichbar" in sync["error"]) == (1, True)
    route.mock(side_effect=lambda _: httpx.Response(200, json=paperless))
    flush(client)
    assert paperless["created"] == "2025-02-01"
    assert record(client, upload)["sync"]["waiting"] == 0


def test_neuere_aenderung_waehrend_des_eintragens_bleibt_vorgemerkt(client, add):
    upload = add(letter())
    client.put(f"/api/uploads/{upload}/fields/dokumentdatum", json={"value": "2025-02-01"})
    with client.app.state.session_factory() as session:
        changes = ChangeRepository(session)
        seen = {item.key: item.queued_at for item in changes.waiting_for(upload)}
        client.put(f"/api/uploads/{upload}/fields/dokumentdatum", json={"value": "2025-03-01"})
        changes.finish(upload, seen)
        session.commit()
    assert record(client, upload)["sync"]["waiting"] == 1


def test_umbenannte_person_wird_nachgezogen(client, add, paperless):
    add(letter(), write=True)
    flush(client)
    person = client.get("/api/persons").json()[0]["id"]
    client.patch(f"/api/persons/{person}", json={"name": "Erika Beispiel"})
    flush(client)
    assert custom(paperless)[FIELDS["Person"]] == "Erika Beispiel"


def test_mehrere_personen_stehen_mit_komma_in_einem_feld(client, add, paperless):
    upload = add(letter(recipient="Erika und Max Mustermann"), write=True)
    flush(client)
    assert custom(paperless)[FIELDS["Person"]] == "Erika Mustermann, Max Mustermann"
    erika, max_ = (person["id"] for person in client.get("/api/persons").json())
    client.patch(f"/api/persons/{max_}", json={"name": "Moritz Mustermann"})
    flush(client)
    assert custom(paperless)[FIELDS["Person"]] == "Erika Mustermann, Moritz Mustermann"
    client.put(f"/api/uploads/{upload}/person", json={"person_ids": [erika]})
    flush(client)
    assert custom(paperless)[FIELDS["Person"]] == "Erika Mustermann"


def test_fremde_leere_felder_bleiben_am_dokument(client, add, paperless):
    paperless["custom_fields"] = [{"field": 9, "value": None}]
    add(letter(), write=True)
    flush(client)
    assert custom(paperless)[9] is None


def test_paperless_aus_steht_bei_allen_wartenden(client, add, paperless, paperless_mock):
    uploads = [add(letter()), add(letter(), document_id=51)]
    for upload in uploads:
        client.put(f"/api/uploads/{upload}/fields/dokumentdatum", json={"value": "2025-02-01"})
    paperless_mock.get("/api/documents/50/").mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(PaperlessUnreachableError):
        flush(client)
    assert all(record(client, upload)["sync"]["error"] for upload in uploads)


def test_waehrend_paperless_antwortet_ist_die_datenbank_frei(client, add, paperless, paperless_mock):
    """Mit offener Änderung auf Paperless zu warten, sperrte SQLite für alle anderen."""
    add(letter(), write=True)
    pending = []

    def watch(session, _context):
        pending.append(session)

    fields = {"Person": "string", "Betrag": "monetary", "Zusammenfassung": "longtext"}
    known = paginated([{"id": FIELDS[n], "name": n, "data_type": kind} for n, kind in fields.items()])

    def answer(_request):
        assert not pending, "Es wird geschrieben, während Paperless noch antwortet"
        return httpx.Response(200, json=known)

    paperless_mock.get("/api/custom_fields/").mock(side_effect=answer)
    event.listen(Session, "after_flush", watch)
    try:
        flush(client)
    finally:
        event.remove(Session, "after_flush", watch)
    assert custom(paperless)[FIELDS["Person"]] == "Erika Mustermann"


def test_eigener_titel_vom_hochladen_bleibt(client, add, paperless):
    upload = add(letter())
    with client.app.state.session_factory() as session:
        row = UploadRepository(session).create(filename="b.pdf", chosen_type="Rechnung", chosen_title="Mein Titel")
        upload = row.id
    add(letter(), upload_id=upload, write=True)
    client.post(f"/api/uploads/{upload}/confirm")
    flush(client)
    assert value(client, upload, "titel")["value"] == "Mein Titel"
    assert paperless["title"] == "Mein Titel"


def test_nachgetragenes_schreibt_titel_und_typ_nicht_zurueck(client, add, paperless):
    """Beides kann der Nutzer vor F06 in Paperless geändert haben."""
    paperless["document_type"] = TYPE_IDS["Mahnung"]
    upload = add(letter(), backfill=True)
    client.post(f"/api/uploads/{upload}/confirm")
    flush(client)
    assert (paperless["title"], paperless["document_type"]) == ("a", TYPE_IDS["Mahnung"])
    assert paperless["correspondent"] == 5


def test_nach_dem_ausschalten_aendert_die_ki_nichts_mehr_in_paperless(client, add, paperless):
    upload = add(letter(), write=True)
    flush(client)
    add(letter(sender="Andere GmbH", recipient="Max Beispiel"), upload_id=upload)
    flush(client)
    assert (paperless["correspondent"], custom(paperless)[FIELDS["Person"]]) == (5, "Erika Mustermann")
    field = value(client, upload, "absender")
    assert (field["value"], field["proposal"], field["open"]) == ("Stadtwerke Musterstadt", "Andere GmbH", True)


# ------------------------------------------------------------ Musterbescheide


@pytest.mark.parametrize("document_id", sorted(PROTECTED_DOCUMENT_IDS))
def test_client_schreibt_nie_in_musterbescheide(paperless_mock, document_id):
    """Ohne vorbereitete Antwort scheiterte jede Anfrage: Es geht keine hinaus."""
    client = PaperlessClient(PAPERLESS_URL, "token")
    with pytest.raises(ProtectedDocumentError):
        asyncio.run(client.update_document(document_id, {"title": "neu"}))
    assert not paperless_mock.calls


def test_angaben_zu_musterbescheiden_bleiben_in_papermind(client, add, paperless_mock):
    paperless_mock.get("/api/documents/1/").respond(json={"id": 1, "title": "alt"})
    upload = add(letter(), write=True, document_id=1)
    client.put(f"/api/uploads/{upload}/fields/absender", json={"value": "Jobcenter"})
    flush(client)
    body = record(client, upload)
    assert (body["sync"]["protected"], body["sync"]["waiting"]) == (True, 0)
    assert value(client, upload, "absender")["value"] == "Jobcenter"
    assert client.patch("/api/documents/1", json={"title": "neu"}).status_code == 403
