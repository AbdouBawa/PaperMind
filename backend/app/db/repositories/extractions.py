"""Datenzugriff für die KI-Auswertungen."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Extraction, ExtractionStatus, RecordField


class ExtractionRepository:
    """Ergebnis der KI-Extraktion je Upload (Tabelle ``extraktion``)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, upload_id: int) -> Extraction | None:
        return self._session.get(Extraction, upload_id)

    def get_many(self, upload_ids: list[int]) -> dict[int, Extraction]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(Extraction).where(Extraction.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def resume_running(self) -> list[int]:
        """Stellt Unterbrochenes auf „wartet“ und nennt alle wartenden Uploads (nach einem Neustart)."""
        open_states = [ExtractionStatus.RUNNING.value, ExtractionStatus.WAITING.value]
        query = select(Extraction).where(Extraction.status.in_(open_states)).order_by(Extraction.upload_id)
        rows = list(self._session.scalars(query))
        for row in rows:
            row.status = ExtractionStatus.WAITING.value
        self._session.commit()
        return [row.upload_id for row in rows]

    def fail_running(self, error_text: str) -> int:
        """Setzt alle laufenden Auswertungen auf Fehler (nach einem Neustart läuft keine mehr)."""
        rows = list(
            self._session.scalars(select(Extraction).where(Extraction.status == ExtractionStatus.RUNNING.value))
        )
        for row in rows:
            row.status = ExtractionStatus.FAILED.value
            row.error_text = error_text
        self._session.commit()
        return len(rows)

    def list_done(self, limit: int) -> list[Extraction]:
        """Fertige Auswertungen, neueste zuerst."""
        query = (
            select(Extraction)
            .where(Extraction.status == ExtractionStatus.DONE.value)
            .order_by(Extraction.updated_at.desc())
            .limit(limit)
        )
        return list(self._session.scalars(query))

    def done_without_record(self) -> list[Extraction]:
        """Fertige Auswertungen von vor F06: Ihre Angaben sind noch nicht übernommen."""
        query = select(Extraction).where(
            Extraction.status == ExtractionStatus.DONE.value,
            Extraction.upload_id.not_in(select(RecordField.upload_id)),
        )
        return list(self._session.scalars(query.order_by(Extraction.upload_id)))

    def done_without_tasks(self) -> list[Extraction]:
        """Auswertungen von vor F07, deren Fristen noch keine Aufgaben sind.

        Auch solche, bei denen eine spätere neue Auswertung scheiterte: Das alte Ergebnis steht dann noch da.
        """
        query = select(Extraction).where(Extraction.result_json.is_not(None), Extraction.tasks_created.is_(False))
        return list(self._session.scalars(query.order_by(Extraction.upload_id)))

    def set(self, upload_id: int, status: ExtractionStatus, **fields: Any) -> Extraction:
        row = self.get(upload_id) or Extraction(upload_id=upload_id)
        row.status = status.value
        for key, value in fields.items():
            setattr(row, key, value)
        self._session.add(row)
        self._session.commit()
        return row
