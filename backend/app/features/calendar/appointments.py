"""Übernimmt gelesene Termine in den Kalender, nach denselben Regeln wie Aufgaben aus Fristen (W02)."""

import json
from dataclasses import asdict, dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, TaskSource, Upload
from app.db.repositories.events import EventRepository
from app.features.tasks.recognize import alike, pair_up

MAX_TITLE = 300


@dataclass(frozen=True)
class FoundAppointment:
    """Ein von der KI gelesener Termin. ``certain``: Tag und Uhrzeit stehen so im Text."""

    title: str
    day: date
    start: str | None
    end: str | None
    place: str | None
    certain: bool

    def doubt(self, today: date) -> str | None:
        """Warum ein Mensch den Termin prüfen soll. ``None``, wenn er sicher ist."""
        if self.day < today:
            return "Der Tag lag beim Auswerten schon in der Vergangenheit"
        if not self.certain:
            return "Tag oder Uhrzeit steht so nicht im gelesenen Text"
        return None


class AppointmentEvents:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._events = EventRepository(session)

    def apply(self, upload: Upload, found: list[FoundAppointment], today: date) -> None:
        """Legt Termine an, frischt unberührte auf und entfernt unberührte, die es nicht mehr gibt."""
        existing = self._events.from_ai(upload.id)
        pairs = pair_up(existing, found, _similarity)
        for index, appointment in enumerate(found):
            event = pairs.get(index)
            if event is None:
                event = CalendarEvent(upload_id=upload.id, source=TaskSource.AI.value)
                self._session.add(event)
            elif event.touched:
                continue
            event.title = appointment.title[:MAX_TITLE]
            event.day, event.start, event.end = appointment.day, appointment.start, appointment.end
            event.place = appointment.place
            event.explanation = appointment.doubt(today)
            event.needs_review = event.explanation is not None
            event.ai_original = json.dumps(asdict(appointment), ensure_ascii=False, default=str)
        kept = {event.id for event in pairs.values()}
        for event in existing:
            if event.id not in kept:
                self._events.remove_untouched(event)
        self._session.commit()
        # Erst jetzt: Der Import kann währenddessen fertig geworden sein
        self._events.link_document(upload.id)


def _similarity(event: CalendarEvent, found: FoundAppointment) -> float:
    """Zwei Prüfungen am selben Tag sind zwei Termine: Der Tag allein reicht nur mit gleicher Uhrzeit."""
    before = json.loads(event.ai_original or "{}")
    same_day = before.get("day") == found.day.isoformat()
    same_time = before.get("start") == found.start
    return alike(before.get("title"), found.title) * 0.9 + (0.7 if same_day and same_time else 0.3 * same_day)
