"""Antwortformat für den Zustandsbericht."""

from pydantic import BaseModel


class PaperlessHealth(BaseModel):
    reachable: bool
    version: str | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str
    paperless: PaperlessHealth
