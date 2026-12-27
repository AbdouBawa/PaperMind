"""Formate für Termine und den Abo-Link."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.db.models import TaskSource

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
ClockTime = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
FreeText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class EventCreate(BaseModel):
    """Ohne ``start`` ist der Termin ganztägig."""

    title: Title
    day: date
    start: ClockTime | None = None
    end: ClockTime | None = None
    place: FreeText | None = None
    note: FreeText | None = None
    paperless_doc_id: int | None = Field(default=None, ge=1)


class EventUpdate(BaseModel):
    """Nicht gesendete Felder bleiben unverändert."""

    title: Title | None = None
    day: date | None = None
    start: ClockTime | None = None
    end: ClockTime | None = None
    place: FreeText | None = None
    note: FreeText | None = None
    # „Stimmt so“: entfernt die Markierung „bitte prüfen“
    confirmed: Literal[True] | None = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    day: date
    start: str | None
    end: str | None
    place: str | None
    note: str | None
    source: TaskSource
    paperless_doc_id: int | None
    upload_id: int | None
    needs_review: bool
    explanation: str | None
    created_at: datetime


class FeedOut(BaseModel):
    """``path`` ohne Rechnername: Unter welcher Adresse PaperMind erreichbar ist, weiß nur der Browser."""

    path: str
