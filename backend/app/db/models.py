"""Eigene Tabellen von PaperMind.

Die Spalten heißen wie im Konzept (deutsch), die Python-Attribute sind englisch.
Statuswerte werden als Text gespeichert, damit die Tabellen unabhängig vom
Datenbanksystem lesbar bleiben.
"""

from datetime import date, datetime, timezone
from enum import StrEnum

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UtcDateTime(TypeDecorator):
    """Zeitpunkt in UTC. SQLite speichert keine Zeitzone, deshalb wird sie beim Lesen ergänzt."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            return value.astimezone(timezone.utc)
        return value

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class UploadStatus(StrEnum):
    UPLOADED = "hochgeladen"
    PROCESSING = "wird_verarbeitet"
    DONE = "fertig"
    FAILED = "fehler"


class TaskPriority(StrEnum):
    LOW = "niedrig"
    MEDIUM = "mittel"
    HIGH = "hoch"


class TaskStatus(StrEnum):
    OPEN = "offen"
    DONE = "erledigt"


class TaskSource(StrEnum):
    MANUAL = "manuell"
    AI = "ki"


class Base(DeclarativeBase):
    pass


class Upload(Base):
    """Ein Upload-Vorgang samt der vom Nutzer gewählten Einordnung.

    ``chosen_type`` ist in Meilenstein 2 die Musterlösung, an der die KI gemessen wird.
    """

    __tablename__ = "uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column("dateiname", String(255))
    chosen_type: Mapped[str] = mapped_column("gewaehlter_typ", String(100))
    paperless_task_id: Mapped[str | None] = mapped_column(String(64), index=True)
    paperless_doc_id: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default=UploadStatus.UPLOADED.value, index=True)
    error_text: Mapped[str | None] = mapped_column("fehlertext", Text)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now, index=True)


class Task(Base):
    """Eine Aufgabe, optional an ein Paperless-Dokument gebunden."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paperless_doc_id: Mapped[int | None] = mapped_column(Integer, index=True)
    description: Mapped[str] = mapped_column("beschreibung", Text)
    due_date: Mapped[date | None] = mapped_column("faellig_am", Date, index=True)
    priority: Mapped[str] = mapped_column("prioritaet", String(10), default=TaskPriority.MEDIUM.value)
    status: Mapped[str] = mapped_column(String(10), default=TaskStatus.OPEN.value, index=True)
    source: Mapped[str] = mapped_column("quelle", String(10), default=TaskSource.MANUAL.value)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)


class ChangeLogEntry(Base):
    """Platzhalter für „Rückgängig“ in einem späteren Meilenstein.

    Die Tabelle wird nur angelegt. In Meilenstein 1 schreibt und liest sie niemand.
    """

    __tablename__ = "aenderungsverlauf"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_id: Mapped[int] = mapped_column(Integer, index=True)
    field: Mapped[str] = mapped_column("feld", String(50))
    old_value: Mapped[str | None] = mapped_column("alter_wert", Text)
    new_value: Mapped[str | None] = mapped_column("neuer_wert", Text)
    source: Mapped[str] = mapped_column("quelle", String(10))
    changed_at: Mapped[datetime] = mapped_column("zeitpunkt", UtcDateTime, default=utc_now)
