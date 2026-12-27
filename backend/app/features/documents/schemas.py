"""Formate für Dokumente. Die Liste ist bewusst schlank (kein Volltext)."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class DocumentSort(StrEnum):
    """Erlaubte Sortierungen. Ein Minus bedeutet absteigend."""

    CREATED_DESC = "-created"
    CREATED_ASC = "created"
    ADDED_DESC = "-added"
    ADDED_ASC = "added"
    TITLE_ASC = "title"
    TITLE_DESC = "-title"


class DocumentOut(BaseModel):
    id: int
    title: str
    document_type: str | None
    document_type_id: int | None
    correspondent: str | None
    # Datum des Dokuments (von Paperless erkannt) und Zeitpunkt der Aufnahme ins Archiv
    created: date | None
    added: datetime | None
    mime_type: str | None
    page_count: int | None
    original_file_name: str | None
    # Eintrag im Eingang, über den Person, Angaben und Verlauf erreichbar sind. ``None``: nie von PaperMind gelesen
    upload_id: int | None = None
    person: str | None = None


class DocumentPage(BaseModel):
    count: int
    page: int
    page_size: int
    results: list[DocumentOut]


class DocumentUpdate(BaseModel):
    """Änderbare Felder. Nicht gesendete Felder bleiben unverändert."""

    title: str | None = Field(default=None, min_length=1, max_length=128)
    # Name eines PaperMind-Typs, ``null`` entfernt den Typ
    document_type: str | None = None

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Der Titel darf nicht leer sein.")
        return value.strip() if value is not None else None
