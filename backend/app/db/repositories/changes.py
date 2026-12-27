"""Verlauf der Änderungen und Warteliste nach Paperless. Beides schreibt nur, das Festschreiben macht der Aufrufer."""

import json
from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import ChangeLogEntry, ChangeSource, PaperlessOriginal, PaperlessQueueItem, utc_now

# Die Person ist keine gewöhnliche Angabe (Tabelle ``dokument_person``), steht aber im selben Verlauf
PERSON_KEY = "person"


class ChangeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ----------------------------------------------------------------- Verlauf

    def log(
        self,
        upload_id: int,
        key: str,
        old: str | None,
        new: str | None,
        source: ChangeSource,
        before: dict[str, Any] | None,
    ) -> None:
        self._session.add(
            ChangeLogEntry(
                upload_id=upload_id,
                field=key,
                old_value=old,
                new_value=new,
                source=source.value,
                before=json.dumps(before, ensure_ascii=False) if before is not None else None,
            )
        )

    def history(self, upload_id: int) -> list[ChangeLogEntry]:
        """Neueste Änderung zuerst."""
        query = select(ChangeLogEntry).where(ChangeLogEntry.upload_id == upload_id).order_by(ChangeLogEntry.id.desc())
        return list(self._session.scalars(query))

    def entry(self, change_id: int) -> ChangeLogEntry | None:
        return self._session.get(ChangeLogEntry, change_id)

    def newest_ids(self, upload_id: int) -> set[int]:
        """Je Angabe die letzte Änderung. Nur sie lässt sich zurücknehmen."""
        query = (
            select(func.max(ChangeLogEntry.id))
            .where(ChangeLogEntry.upload_id == upload_id)
            .group_by(ChangeLogEntry.field)
        )
        return set(self._session.scalars(query))

    # -------------------------------------------------------------- Warteliste

    def mark(self, upload_id: int, key: str) -> None:
        self._session.merge(PaperlessQueueItem(upload_id=upload_id, key=key, queued_at=utc_now(), error_text=None))

    def waiting(self) -> dict[int, list[PaperlessQueueItem]]:
        """Alles Wartende je Upload, das Älteste zuerst."""
        grouped: dict[int, list[PaperlessQueueItem]] = defaultdict(list)
        for item in self.all_waiting():
            grouped[item.upload_id].append(item)
        return dict(grouped)

    def all_waiting(self) -> list[PaperlessQueueItem]:
        return list(self._session.scalars(select(PaperlessQueueItem).order_by(PaperlessQueueItem.queued_at)))

    def waiting_for(self, upload_id: int) -> list[PaperlessQueueItem]:
        return list(self._session.scalars(select(PaperlessQueueItem).where(PaperlessQueueItem.upload_id == upload_id)))

    def finish(self, upload_id: int, seen: dict[str, datetime]) -> None:
        """Streicht Erledigtes. Was währenddessen erneut geändert wurde, bleibt stehen."""
        for key, queued_at in seen.items():
            self._session.execute(
                delete(PaperlessQueueItem).where(
                    PaperlessQueueItem.upload_id == upload_id,
                    PaperlessQueueItem.key == key,
                    PaperlessQueueItem.queued_at == queued_at,
                )
            )

    # ------------------------------------------------- Stand davor in Paperless

    def original(self, upload_id: int, key: str) -> PaperlessOriginal | None:
        return self._session.get(PaperlessOriginal, (upload_id, key))

    def remember_original(self, upload_id: int, key: str, value: Any) -> None:
        if self.original(upload_id, key) is None:
            self._session.add(PaperlessOriginal(upload_id=upload_id, key=key, value_json=json.dumps(value)))

    def forget_upload(self, upload_id: int) -> None:
        for table in (ChangeLogEntry, PaperlessQueueItem, PaperlessOriginal):
            self._session.execute(delete(table).where(table.upload_id == upload_id))
