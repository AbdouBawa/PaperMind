"""Formate für Dokumente. Die Liste ist bewusst schlank (kein Volltext)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentOut(BaseModel):
    """Typ, Absender und Datum gelten so, wie sie in PaperMind stehen, sonst wie in Paperless (``catalog.py``)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    document_type: str | None
    document_type_id: int | None
    correspondent: str | None
    # Datum des Dokuments und Zeitpunkt der Aufnahme ins Archiv
    created: date | None
    added: datetime | None
    mime_type: str | None
    page_count: int | None
    original_file_name: str | None
    # Eintrag im Eingang, über den Person, Angaben und Verlauf erreichbar sind. ``None``: nie von PaperMind gelesen
    upload_id: int | None = None
    # Namen aller Personen, denen das Dokument gehört
    persons: list[str] = []


class DocumentGroupOut(BaseModel):
    """Gruppe auf dieser Seite, in der Reihenfolge von ``results``. ``count`` zählt über alle Seiten."""

    model_config = ConfigDict(from_attributes=True)

    # Typ, Name der Person oder Monat („2026-03“). ``None``: ohne Angabe
    value: str | None
    count: int
    on_page: int
    # Hat schon auf einer Seite davor begonnen
    continued: bool


class DocumentPage(BaseModel):
    """``count`` zählt Zeilen (zum Blättern), ``documents`` Dokumente.

    Nach Person gruppiert steht ein gemeinsames Dokument unter jeder, dann ist ``count`` größer.
    """

    count: int
    documents: int
    page: int
    page_size: int
    results: list[DocumentOut]
    # Leer, wenn nicht gruppiert wird
    groups: list[DocumentGroupOut]


class SenderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    documents: int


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
