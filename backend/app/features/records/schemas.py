"""Formate für Angaben, Verlauf und den Stand gegenüber Paperless."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import ChangeSource
from app.features.persons.schemas import DocumentPersonOut


class RecordFieldOut(BaseModel):
    """``value`` gilt, ``proposal`` schlägt die KI vor. ``open``: Der Mensch muss noch entscheiden."""

    model_config = ConfigDict(from_attributes=True)

    key: str
    label: str
    kind: str
    value: str | None
    proposal: str | None
    # Feste Regel, keine Wahrscheinlichkeit: 0,95 im Text belegt, 0,7 von der KI formuliert, 0,5 nicht belegt, 0 leer
    confidence: float
    reference: str | None
    source: ChangeSource
    open: bool
    mirrored: bool


class ChangeOut(BaseModel):
    id: int
    key: str
    label: str
    old_value: str | None
    new_value: str | None
    source: ChangeSource
    changed_at: datetime
    can_undo: bool


class SyncOut(BaseModel):
    """``waiting``: Angaben, die noch nach Paperless müssen. ``automatic``: Sicheres geht ohne Klick dorthin."""

    automatic: bool
    protected: bool
    waiting: int
    error: str | None


class RecordOut(BaseModel):
    upload_id: int
    fields: list[RecordFieldOut]
    person: DocumentPersonOut | None
    needs_review: bool
    history: list[ChangeOut]
    sync: SyncOut


class AcceptedProposals(BaseModel):
    """Feld und Vorschlag, wie sie auf dem Bildschirm standen."""

    values: dict[str, str]


class FieldDecision(BaseModel):
    """``null`` verwirft die Angabe."""

    value: str | None = Field(max_length=2000)
