"""Kalender: Termine, Download als ``.ics`` und Abo-Link. Aufgaben kommen aus ``/tasks``."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, TaskSource, TaskStatus
from app.db.repositories.events import EventRepository
from app.db.repositories.tasks import TaskRepository
from app.errors import NotFoundError, ValidationError
from app.features.calendar.ics import build_calendar
from app.features.calendar.schemas import EventCreate, EventOut, EventUpdate, FeedOut
from app.web.deps import get_session

router = APIRouter(prefix="/calendar", tags=["Kalender"])

Db = Annotated[Session, Depends(get_session)]


@router.get("/events", response_model=list[EventOut])
def list_events(
    session: Db,
    first: Annotated[date | None, Query(alias="from", description="Ab diesem Tag")] = None,
    last: Annotated[date | None, Query(alias="to", description="Bis einschließlich")] = None,
) -> list[CalendarEvent]:
    return EventRepository(session).between(first, last)


@router.post("/events", response_model=EventOut, status_code=201)
def create_event(body: EventCreate, session: Db) -> CalendarEvent:
    _check_times(body.start, body.end)
    return EventRepository(session).create(**body.model_dump(), source=TaskSource.MANUAL.value)


@router.patch("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, body: EventUpdate, session: Db) -> CalendarEvent:
    events = EventRepository(session)
    event = _load(events, event_id)
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise ValidationError("Keine Änderung angegeben.")
    changes.pop("confirmed", None)
    for key in ("title", "day"):
        if key in changes and changes[key] is None:
            raise ValidationError("Titel und Tag dürfen nicht leer sein.")
    _check_times(changes.get("start", event.start), changes.get("end", event.end))
    for key, value in changes.items():
        setattr(event, key, value)
    event.touched, event.needs_review = True, False
    return events.save(event)


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, session: Db) -> Response:
    events = EventRepository(session)
    events.delete(_load(events, event_id))
    return Response(status_code=204)


# ------------------------------------------------------------------ Export


@router.get("/feed")
def get_feed(session: Db) -> FeedOut:
    return _feed(EventRepository(session).feed_key())


@router.post("/feed/renew")
def renew_feed(session: Db) -> FeedOut:
    """Neuer Abo-Link, der alte gilt sofort nicht mehr."""
    return _feed(EventRepository(session).renew_feed_key())


@router.get("/feed/{key}.ics")
def subscribe(key: str, session: Db) -> Response:
    """Für fremde Kalender-Programme. Geschützt nur durch den Schlüssel im Link."""
    if not EventRepository(session).is_feed_key(key):
        raise NotFoundError("Diesen Abo-Link gibt es nicht (mehr).")
    return _ics(session)


@router.get("/export.ics")
def download(session: Db) -> Response:
    """Einmaliger Export, spätere Änderungen kommen nicht mit."""
    return _ics(session, {"Content-Disposition": 'attachment; filename="papermind.ics"'})


def _ics(session: Session, headers: dict[str, str] | None = None) -> Response:
    open_tasks = TaskRepository(session).list(status=TaskStatus.OPEN.value)
    content = build_calendar(open_tasks, EventRepository(session).between())
    # Kein Zwischenspeichern: Nach „Neuen Link erstellen“ darf nichts Altes mehr ausgeliefert werden
    return Response(content, media_type="text/calendar", headers={"Cache-Control": "no-store", **(headers or {})})


def _feed(key: str) -> FeedOut:
    return FeedOut(path=f"/api/calendar/feed/{key}.ics")


def _check_times(start: str | None, end: str | None) -> None:
    if end is not None and start is None:
        raise ValidationError("Eine Endzeit braucht auch eine Startzeit.")
    if start is not None and end is not None and end <= start:
        raise ValidationError("Die Endzeit muss nach der Startzeit liegen.")


def _load(events: EventRepository, event_id: int) -> CalendarEvent:
    event = events.get(event_id)
    if event is None:
        raise NotFoundError(f"Termin {event_id} gibt es nicht.")
    return event
