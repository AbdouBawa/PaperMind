"""Datenzugriff für Termine und den Schlüssel des Abo-Links."""

import secrets
from datetime import date
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, CalendarFeed, TaskSource, Upload, utc_now


class EventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields: Any) -> CalendarEvent:
        return self.save(CalendarEvent(**fields))

    def save(self, event: CalendarEvent) -> CalendarEvent:
        self._session.add(event)
        self._session.commit()
        return event

    def get(self, event_id: int) -> CalendarEvent | None:
        event = self._session.get(CalendarEvent, event_id)
        return None if event is None or event.deleted_at is not None else event

    def between(self, first: date | None = None, last: date | None = None) -> list[CalendarEvent]:
        """Termine nach Tag und Uhrzeit, ganztägige zuerst."""
        query = select(CalendarEvent).where(CalendarEvent.deleted_at.is_(None))
        if first is not None:
            query = query.where(CalendarEvent.day >= first)
        if last is not None:
            query = query.where(CalendarEvent.day <= last)
        query = query.order_by(CalendarEvent.day, CalendarEvent.start.is_not(None), CalendarEvent.start)
        return list(self._session.scalars(query))

    def delete(self, event: CalendarEvent) -> None:
        """Von der KI Gelesenes wird nur versteckt, damit es bei einer neuen Auswertung nicht wiederkommt."""
        if event.source == TaskSource.AI.value:
            event.deleted_at, event.touched = utc_now(), True
        else:
            self._session.delete(event)
        self._session.commit()

    # ----------------------------------------------------------- aus der Auswertung

    def from_ai(self, upload_id: int) -> list[CalendarEvent]:
        """Alle Termine aus einem Upload, auch gelöschte."""
        query = select(CalendarEvent).where(CalendarEvent.upload_id == upload_id).order_by(CalendarEvent.id)
        return list(self._session.scalars(query))

    def link_document(self, upload_id: int) -> None:
        """Trägt das Paperless-Dokument nach, sobald der Import fertig ist."""
        document = select(Upload.paperless_doc_id).where(Upload.id == upload_id).scalar_subquery()
        self._session.execute(
            update(CalendarEvent).where(CalendarEvent.upload_id == upload_id).values(paperless_doc_id=document)
        )
        self._session.commit()

    def remove_untouched(self, event: CalendarEvent) -> None:
        self._session.execute(
            delete(CalendarEvent).where(CalendarEvent.id == event.id, CalendarEvent.touched.is_(False))
        )

    def forget_upload(self, upload_id: int) -> None:
        self._session.execute(
            delete(CalendarEvent).where(CalendarEvent.upload_id == upload_id, CalendarEvent.touched.is_(False))
        )

    # -------------------------------------------------------------------- Abo-Link

    def feed_key(self) -> str:
        """Schlüssel des Abo-Links, beim ersten Mal entsteht er."""
        feed = self._session.scalar(select(CalendarFeed))
        return feed.key if feed is not None else self.renew_feed_key()

    def renew_feed_key(self) -> str:
        """Neuer Schlüssel. Der alte Link führt danach ins Leere."""
        key = secrets.token_urlsafe(32)
        self._session.execute(delete(CalendarFeed))
        self._session.add(CalendarFeed(key=key))
        self._session.commit()
        return key

    def is_feed_key(self, key: str) -> bool:
        feed = self._session.scalar(select(CalendarFeed))
        return feed is not None and secrets.compare_digest(feed.key.encode(), key.encode())
