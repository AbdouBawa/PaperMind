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
    """Zuordnung eines Dokuments. ``status`` „unklar“: ``candidates`` nennt, wer gemeint sein könnte."""

    model_config = ConfigDict(from_attributes=True)

    upload_id: int
    status: PersonLinkStatus
    person: PersonRef | None
    read_name: str | None
    candidates: list[PersonRef]
    needs_review: bool


class PersonChoice(BaseModel):
    """Entweder eine vorhandene Person, ein neuer Name oder beides leer: „ohne Person“."""

    person_id: int | None = None
    new_name: str | None = Field(default=None, min_length=1, max_length=100)
