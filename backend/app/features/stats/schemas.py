"""Kennzahlen für das Dashboard."""

from pydantic import BaseModel


class StatsOut(BaseModel):
    # ``None``, wenn Paperless gerade nicht erreichbar ist
    documents_total: int | None
    uploads_last_7_days: int
    tasks_open: int
    tasks_overdue: int
    # Offene Aufgaben mit Fälligkeit heute bis in sechs Tagen
    tasks_due_this_week: int
    tasks_done: int
