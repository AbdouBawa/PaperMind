"""Datenzugriff für den Lesestand der Uploads."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ReadState, ReadStatus


class ReadStateRepository:
    """Lesestand je Upload (Tabelle ``lesestand``)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def refreshed(self, upload_id: int) -> ReadState | None:
        """Wie ``get``, aber frisch aus der Datenbank (der Stand wurde in einer anderen Sitzung geändert)."""
        state = self.get(upload_id)
        if state is not None:
            self._session.refresh(state)
        return state

    def get(self, upload_id: int) -> ReadState | None:
        return self._session.get(ReadState, upload_id)

    def get_many(self, upload_ids: list[int]) -> dict[int, ReadState]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(ReadState).where(ReadState.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def set(self, upload_id: int, status: ReadStatus, **fields: Any) -> ReadState:
        state = self.get(upload_id) or ReadState(upload_id=upload_id)
        state.status = status.value
        for key, value in fields.items():
            setattr(state, key, value)
        self._session.add(state)
        self._session.commit()
        return state

    def unfinished(self) -> list[int]:
        """Uploads, deren Lesen beim letzten Beenden noch wartete oder lief."""
        query = (
            select(ReadState.upload_id)
            .where(ReadState.status.in_([ReadStatus.WAITING.value, ReadStatus.READING.value]))
            .order_by(ReadState.upload_id)
        )
        return list(self._session.scalars(query))
