"""Datenzugriff für die geltenden Angaben je Dokument."""

from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.db.models import (
    ChangeSource,
    DocumentPerson,
    PersonLinkStatus,
    RecordField,
    Task,
    TaskStatus,
    Upload,
    UploadStatus,
)
from app.db.repositories.changes import PERSON_KEY, ChangeRepository

# Diese Angaben kennt auch Paperless, alle anderen stehen nur in PaperMind
PAPERLESS_KEYS = frozenset({"typ", "absender", "dokumentdatum", "titel", "gesamtbetrag", "zusammenfassung", PERSON_KEY})
# Fehlen sie oder sind sie unsicher, gehört das Dokument unter „Prüfen“
REVIEW_KEYS = ("typ", "absender", "dokumentdatum")


class RecordRepository:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._changes = ChangeRepository(session)

    def fields(self, upload_id: int) -> list[RecordField]:
        query = select(RecordField).where(RecordField.upload_id == upload_id).order_by(RecordField.position)
        return list(self._session.scalars(query))

    def field(self, upload_id: int, key: str) -> RecordField | None:
        return self._session.get(RecordField, (upload_id, key))

    def values(self, upload_ids: list[int] | None, key: str) -> dict[int, str]:
        """Geltende Werte einer Angabe zu diesen Uploads, ``None``: zu allen. Ohne Wert kein Eintrag."""
        query = select(RecordField).where(RecordField.key == key, RecordField.value.is_not(None))
        if upload_ids is not None:
            query = query.where(RecordField.upload_id.in_(upload_ids))
        return {row.upload_id: row.value or "" for row in self._session.scalars(query)}

    def readings(self, key: str) -> dict[int, str]:
        """Diese Angabe je Dokument, auch wenn sie noch nicht bestätigt ist (dann der Vorschlag der KI)."""
        rows = self._session.scalars(select(RecordField).where(RecordField.key == key))
        return {row.upload_id: value for row in rows if (value := row.value or row.proposal)}

    def add(self, field: RecordField) -> None:
        self._session.add(field)

    def delete(self, field: RecordField) -> None:
        self._session.delete(field)

    def change(
        self, field: RecordField, value: str | None, *, by: ChangeSource, open_: bool, mirrored: bool, source: str = ""
    ) -> None:
        """Setzt den Wert, schreibt den Verlauf und merkt die Angabe für Paperless vor."""
        before = {"value": field.value, "source": field.source, "open": field.open, "mirrored": field.mirrored}
        if field.value != value:
            self._changes.log(field.upload_id, field.key, field.value, value, by, before)
        touched = field.mirrored or mirrored
        field.value, field.source, field.open, field.mirrored = value, source or by.value, open_, mirrored
        if touched and field.key in PAPERLESS_KEYS:
            self._changes.mark(field.upload_id, field.key)

    def to_review(self, limit: int) -> list[Upload]:
        """Dokumente mit offener Entscheidung, neueste zuerst. Abgelehnte Importe ausgenommen."""
        open_fields = select(RecordField.upload_id).where(RecordField.open, RecordField.key.in_(REVIEW_KEYS))
        open_persons = select(DocumentPerson.upload_id).where(
            DocumentPerson.status != PersonLinkStatus.ASSIGNED.value, DocumentPerson.source == ChangeSource.AI.value
        )
        unsure_deadlines = select(Task.upload_id).where(
            Task.upload_id.is_not(None),
            Task.needs_review,
            Task.status == TaskStatus.OPEN.value,
            Task.deleted_at.is_(None),
        )
        query = (
            select(Upload)
            .where(
                Upload.status != UploadStatus.FAILED.value,
                or_(*(Upload.id.in_(ids) for ids in (open_fields, open_persons, unsure_deadlines))),
            )
            .order_by(Upload.id.desc())
            .limit(limit)
        )
        return list(self._session.scalars(query))

    def forget_upload(self, upload_id: int) -> None:
        self._session.execute(delete(RecordField).where(RecordField.upload_id == upload_id))
        self._changes.forget_upload(upload_id)

    @staticmethod
    def restore(field: RecordField, before: dict[str, Any]) -> dict[str, Any]:
        """Stand aus dem Verlauf in den Parametern von ``change``."""
        return {
            "value": before.get("value"),
            "open_": bool(before.get("open")),
            "mirrored": bool(before.get("mirrored")),
            "source": str(before.get("source") or field.source),
        }
