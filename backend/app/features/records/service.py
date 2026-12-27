"""Geltende Angaben eines Dokuments: aus der Auswertung übernehmen, entscheiden, zurücknehmen (F06)."""

import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import ChangeLogEntry, ChangeSource, RecordField, Upload
from app.db.repositories.changes import PERSON_KEY, ChangeRepository
from app.db.repositories.records import REVIEW_KEYS, RecordRepository
from app.errors import AppError, NotFoundError, ValidationError
from app.features.persons.service import PersonService, assign_lock
from app.features.records.values import clean_sender, normalize

# Ab hier gilt ein Wert als sicher (``extraction.result.SAFE``: steht so im gelesenen Text)
SAFE_CONFIDENCE = 0.95
TYPE_KEY = "typ"
# Ohne Wahl des Menschen bestimmt die KI den Typ. Belegen lässt er sich im Text nicht
AI_TYPE_CONFIDENCE = 0.7
TITLE_KEY = "titel"


class ChangeOutdatedError(AppError):
    status_code = 409
    code = "change_outdated"


@dataclass(frozen=True)
class Finding:
    """Eine von der KI gelesene Angabe. ``kind``: text, date, amount oder worded (von der KI formuliert)."""

    key: str
    label: str
    kind: str
    value: str | None
    confidence: float
    reference: str | None

    @property
    def certain(self) -> bool:
        """Titel, Zusammenfassung und Typ sind nie im Text belegt, gelten aber gleich (F06 und F01, Annahmen)."""
        return bool(self.value) and (self.confidence >= SAFE_CONFIDENCE or self.kind in ("worded", "type"))


class RecordService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._records = RecordRepository(session)
        self._changes = ChangeRepository(session)

    # -------------------------------------------------------------- Auswertung

    def apply(
        self, upload: Upload, doc_type: str, findings: list[Finding], *, write: bool, backfill: bool = False
    ) -> None:
        """Übernimmt eine Auswertung.

        ``write``: Sicheres geht ohne Klick auch nach Paperless. ``backfill``: Auswertung von vor F06. Titel und Typ
        kann der Nutzer seitdem in Paperless geändert haben, darum schreibt PaperMind sie nicht von sich aus zurück.
        """
        # Erst die Sperre, dann schreiben: Endpunkte halten sie ebenfalls, während sie auf die Datenbank warten
        with assign_lock:
            if upload.chosen_type is not None:
                self._apply_type(upload, upload.chosen_type, doc_type, mirrored=not backfill)
            else:
                by_ai = Finding(TYPE_KEY, "Dokumenttyp", "type", doc_type, AI_TYPE_CONFIDENCE, None)
                self._apply_finding(upload, by_ai, 0, write=write)
            for position, finding in enumerate(findings, start=1):
                self._apply_finding(upload, finding, position, write=write)
            if backfill and (title := self._records.field(upload.id, TITLE_KEY)) is not None:
                title.value = None
            # Angaben des alten Typs, die kein Mensch bestätigt hat, gibt es nach einem Typwechsel nicht mehr
            known = {finding.key for finding in findings} | {TYPE_KEY}
            for field in self._records.fields(upload.id):
                if field.key not in known and field.source != ChangeSource.HUMAN.value:
                    self._records.delete(field)
            recipient = next((f for f in findings if f.key == "empfaenger"), None)
            PersonService(self._session).assign(
                upload.id,
                recipient.value if recipient else None,
                certain=recipient is not None and recipient.certain,
                mirrored=write,
            )
            self._session.commit()

    def _apply_finding(self, upload: Upload, finding: Finding, position: int, *, write: bool) -> None:
        value = clean_sender(finding.value) if finding.key == "absender" and finding.value else finding.value
        field = self._records.field(upload.id, finding.key) or self._new_field(upload.id, finding)
        field.label, field.kind, field.position = finding.label, finding.kind, position
        field.proposal, field.confidence, field.reference = value, finding.confidence, finding.reference
        if finding.key == TITLE_KEY and upload.chosen_title and field.value is None:
            field.value, field.source, field.mirrored = upload.chosen_title, ChangeSource.HUMAN.value, True
        if field.source == ChangeSource.HUMAN.value:
            return
        if field.mirrored and not write and value != field.value:
            # Steht schon in Paperless, und ohne Schalter ändert die KI dort nichts ohne Klick
            field.open = True
        elif finding.certain:
            self._records.change(field, value, by=ChangeSource.AI, open_=False, mirrored=write or field.mirrored)
        else:
            field.open = finding.key in REVIEW_KEYS or value is not None

    def _new_field(self, upload_id: int, finding: Finding) -> RecordField:
        field = RecordField(
            upload_id=upload_id, key=finding.key, source=ChangeSource.AI.value, open=False, mirrored=False
        )
        self._records.add(field)
        return field

    def _apply_type(self, upload: Upload, chosen: str, doc_type: str, *, mirrored: bool) -> None:
        """Der Mensch hat den Typ beim Hochladen gewählt. Sieht die KI einen anderen, wird gefragt."""
        field = self._records.field(upload.id, TYPE_KEY)
        matches = doc_type == chosen
        if field is None:
            field = RecordField(
                upload_id=upload.id,
                key=TYPE_KEY,
                label="Dokumenttyp",
                kind="type",
                position=0,
                value=chosen,
                source=ChangeSource.HUMAN.value,
                open=not matches,
                mirrored=mirrored,
            )
            self._records.add(field)
        elif field.open:
            field.open = doc_type != field.value
        field.proposal, field.confidence = doc_type, SAFE_CONFIDENCE if doc_type == field.value else 0.5
        field.reference = f"deine Wahl beim Hochladen: {chosen}"

    # ------------------------------------------------------------- Entscheiden

    def decide(self, upload_id: int, key: str, value: str | None) -> None:
        """Der Mensch übernimmt, ändert oder verwirft (``None``)."""
        field = self._field(upload_id, key)
        new = normalize(field.kind, value) if value is not None else None
        self._records.change(field, new, by=ChangeSource.HUMAN, open_=False, mirrored=new is not None)
        self._session.commit()

    def accept(self, upload_id: int, shown: dict[str, str]) -> None:
        """Übernimmt mehrere Vorschläge auf einmal.

        Was sich seit dem Anzeigen geändert hat oder kein gültiger Wert ist, bleibt offen.
        """
        for field in self._records.fields(upload_id):
            if not field.open or field.proposal is None or shown.get(field.key) != field.proposal:
                continue
            try:
                value = normalize(field.kind, field.proposal)
            except ValidationError:
                continue  # z. B. „Ende Januar“ als Datum: Das muss der Mensch selbst eintragen
            self._records.change(field, value, by=ChangeSource.HUMAN, open_=False, mirrored=True)
        self._session.commit()

    def confirm(self, upload_id: int) -> None:
        """Alles, was nicht offen ist, stimmt: Es gilt als vom Menschen gesetzt und geht nach Paperless."""
        for field in self._records.fields(upload_id):
            # Der Typ aus dem Hochladen steht schon in Paperless oder wurde dort geändert
            untouched_type = field.key == TYPE_KEY and field.source == ChangeSource.HUMAN.value
            if not field.open and field.value is not None and not untouched_type:
                self._records.change(field, field.value, by=ChangeSource.HUMAN, open_=False, mirrored=True)
        self._session.commit()
        PersonService(self._session).confirm(upload_id)

    def undo(self, change_id: int) -> int:
        """Nimmt die letzte Änderung einer Angabe zurück. Rückgabe ist die Upload-ID."""
        entry = self._changes.entry(change_id)
        if entry is None:
            raise NotFoundError("Diese Änderung gibt es nicht.")
        if entry.before is None:
            raise ChangeOutdatedError("Diese Änderung lässt sich nicht zurücknehmen.")
        if change_id not in self._changes.newest_ids(entry.upload_id):
            raise ChangeOutdatedError("Die Angabe wurde inzwischen noch einmal geändert.")
        before = json.loads(entry.before)
        by_ai = entry.source == ChangeSource.AI.value
        if entry.field == PERSON_KEY:
            PersonService(self._session).undo(entry.upload_id, before, by_ai=by_ai)
            return entry.upload_id
        self._undo_field(entry, before, by_ai=by_ai)
        self._session.commit()
        return entry.upload_id

    def _undo_field(self, entry: ChangeLogEntry, before: dict[str, object], *, by_ai: bool) -> None:
        field = self._field(entry.upload_id, entry.field)
        state = self._records.restore(field, before)
        if by_ai:
            # Der Mensch will den Wert der KI nicht: Sie darf ihn bei der nächsten Auswertung nicht wieder setzen
            state.update(open_=False, source=ChangeSource.HUMAN.value)
        self._records.change(field, by=ChangeSource.HUMAN, **state)

    def _field(self, upload_id: int, key: str) -> RecordField:
        field = self._records.field(upload_id, key)
        if field is None:
            raise NotFoundError("Diese Angabe gibt es zu dem Dokument nicht.")
        return field
