"""Kalenderdatei (iCalendar, RFC 5545) aus offenen Aufgaben und Terminen, für Download und Abo."""

from collections.abc import Iterable
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event

from app.db.models import CalendarEvent, Task

ZONE = ZoneInfo("Europe/Berlin")
# Ohne genannte Endzeit. Ganz ohne Dauer zeigen manche Kalender den Termin nicht an
DEFAULT_LENGTH = timedelta(hours=1)


def build_calendar(tasks: Iterable[Task], events: Iterable[CalendarEvent]) -> bytes:
    calendar = Calendar()
    calendar.add("prodid", "-//PaperMind//Kalender//DE")
    calendar.add("version", "2.0")
    calendar.add("method", "PUBLISH")
    calendar.add("x-wr-calname", "PaperMind")
    calendar.add("x-wr-timezone", ZONE.key)
    for task in tasks:
        if task.due_date is not None:
            entry = _entry(f"aufgabe-{task.id}", task.description, task.created_at, task.needs_review, task.explanation)
            entry.add("dtstart", task.due_date)
            entry.add("dtend", task.due_date + timedelta(days=1))
            # Eine Frist belegt den Tag nicht
            entry.add("transp", "TRANSPARENT")
            calendar.add_component(entry)
    for event in events:
        entry = _entry(f"termin-{event.id}", event.title, event.created_at, event.needs_review, event.explanation)
        if event.start is None:
            entry.add("dtstart", event.day)
            entry.add("dtend", event.day + timedelta(days=1))
        else:
            start = datetime.combine(event.day, time.fromisoformat(event.start), ZONE)
            end = datetime.combine(event.day, time.fromisoformat(event.end), ZONE) if event.end else None
            entry.add("dtstart", start)
            entry.add("dtend", end or start + DEFAULT_LENGTH)
        if event.place:
            entry.add("location", event.place)
        if event.note:
            _describe(entry, event.note)
        calendar.add_component(entry)
    calendar.add_missing_timezones()
    return bytes(calendar.to_ical())


def _entry(uid: str, title: str, created: datetime, needs_review: bool, reason: str | None) -> Event:
    entry = Event()
    # Gleiche Kennung bei jedem Abruf: Der fremde Kalender aktualisiert den Eintrag, statt ihn zu verdoppeln
    entry.add("uid", f"{uid}@papermind")
    entry.add("dtstamp", created)
    entry.add("summary", title)
    if needs_review:
        _describe(entry, f"Bitte prüfen: {reason or 'nicht sicher erkannt'}")
    return entry


def _describe(entry: Event, text: str) -> None:
    before = entry.pop("description", None)
    entry.add("description", f"{before}\n{text}" if before else text)
