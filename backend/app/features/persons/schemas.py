"""Formate für Personen."""

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import PersonLinkStatus


class PersonOut(BaseModel):
    id: int
    name: str
    documents: int


class PersonIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class PersonMerge(BaseModel):
    into: int


class PersonRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class DocumentPersonOut(BaseModel):
    """Zuordnung eines Dokuments. ``status`` „unklar“: ``candidates`` nennt, wer gemeint sein könnte.

    ``several``: Der Brief geht an mehrere, ``preselected`` (IDs) sollte die Oberfläche schon ankreuzen.
    ``remembered``: Die Antwort gilt auch für spätere Briefe mit diesem Empfänger.
    """

    model_config = ConfigDict(from_attributes=True)

    upload_id: int
    status: PersonLinkStatus
    persons: list[PersonRef]
    read_name: str | None
    candidates: list[PersonRef]
    preselected: list[int]
    several: bool
    remembered: bool
    needs_review: bool


class PersonChoice(BaseModel):
    """Alle Personen des Dokuments, ``new_name`` kommt neu dazu. Beides leer: „ohne Person“."""

    # Ein noch offener Browser-Tab von vor W05 schickt ``person_id``. Ohne Fehler hieße das still „ohne Person“
    model_config = ConfigDict(extra="forbid")

    person_ids: list[int] = Field(default=[], max_length=50)
    new_name: str | None = Field(default=None, min_length=1, max_length=100)
