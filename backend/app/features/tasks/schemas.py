"""Formate für Aufgaben."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.models import TaskPriority, TaskSource, TaskStatus


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        raise ValueError("Die Beschreibung darf nicht leer sein.")
    return value


class TaskCreate(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    due_date: date | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    paperless_doc_id: int | None = Field(default=None, ge=1)

    _clean = field_validator("description")(_clean_description)


class TaskUpdate(BaseModel):
    """Nicht gesendete Felder bleiben unverändert. ``due_date: null`` entfernt die Frist."""

    description: str | None = Field(default=None, min_length=1, max_length=500)
    due_date: date | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None

    _clean = field_validator("description")(_clean_description)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    paperless_doc_id: int | None
    description: str
    due_date: date | None
    priority: TaskPriority
    status: TaskStatus
    source: TaskSource
    created_at: datetime
