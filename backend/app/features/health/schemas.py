"""Antwortformat für den Zustandsbericht."""

from pydantic import BaseModel


class PaperlessHealth(BaseModel):
    reachable: bool
    version: str | None = None
    detail: str | None = None


class AiHealth(BaseModel):
    """Antwortet LM Studio? Welche Modelle geladen sind, steht in ``/api/models``."""

    reachable: bool


class HealthResponse(BaseModel):
    status: str
    paperless: PaperlessHealth
    ai: AiHealth
