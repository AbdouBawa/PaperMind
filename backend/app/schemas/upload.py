"""Antwortformat für Uploads."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import UploadStatus


class UploadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    chosen_type: str
    status: UploadStatus
    error_text: str | None
    paperless_task_id: str | None
    paperless_doc_id: int | None
    created_at: datetime


class UploadConfig(BaseModel):
    """Grenzen, die die Oberfläche schon vor dem Hochladen prüfen kann."""

    max_upload_mb: int
    allowed_extensions: list[str]
