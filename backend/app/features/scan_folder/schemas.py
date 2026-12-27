"""Antwortformat für den Scan-Ordner."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import ScanNoticeKind


class ScanNoticeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    kind: ScanNoticeKind
    text: str
    # Nur bei „vorhanden“: das Dokument, das es schon gibt
    paperless_doc_id: int | None
    created_at: datetime


class ScanOverviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    problem: str | None
    pending: int
    notices: list[ScanNoticeOut]
