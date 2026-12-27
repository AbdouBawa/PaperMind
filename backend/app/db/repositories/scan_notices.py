"""Datenzugriff für Meldungen aus dem Scan-Ordner."""

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import ScanNotice, ScanNoticeKind


class ScanNoticeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def put(
        self, *, filename: str, stored_as: str, kind: ScanNoticeKind, text: str, upload_id: int | None = None
    ) -> ScanNotice:
        """Ersetzt eine Meldung zum selben Platz: Sie stammt von einem Versuch, der vor dem Verschieben abbrach."""
        self._session.execute(
            delete(ScanNotice).where(ScanNotice.kind == kind.value, ScanNotice.stored_as == stored_as)
        )
        notice = ScanNotice(filename=filename, stored_as=stored_as, kind=kind.value, text=text, upload_id=upload_id)
        self._session.add(notice)
        self._session.commit()
        return notice

    def get(self, notice_id: int) -> ScanNotice | None:
        return self._session.get(ScanNotice, notice_id)

    def delete(self, notice: ScanNotice) -> None:
        self._session.delete(notice)
        self._session.commit()

    def since(self, since: datetime) -> list[ScanNotice]:
        """Neueste zuerst. Fehler immer, „schon vorhanden“ nur, solange es neu ist."""
        query = select(ScanNotice).where(
            (ScanNotice.kind == ScanNoticeKind.FAILED.value) | (ScanNotice.created_at >= since)
        )
        return list(self._session.scalars(query.order_by(ScanNotice.id.desc())))
