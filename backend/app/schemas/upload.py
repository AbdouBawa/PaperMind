"""Antwortformat für Uploads."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import ReadState, ReadStatus, Upload, UploadStatus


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
    # Lesen und Indexieren (Tabelle ``lesestand``). ``None``: nie eingereiht, z. B. Uploads aus Meilenstein 1
    read_status: ReadStatus | None = None
    read_error: str | None = None
    read_pages: int | None = None
    read_seconds: float | None = None


class UploadConfig(BaseModel):
    """Grenzen, die die Oberfläche schon vor dem Hochladen prüfen kann."""

    max_upload_mb: int
    allowed_extensions: list[str]


def upload_out(upload: Upload, state: ReadState | None) -> UploadOut:
    out = UploadOut.model_validate(upload)
    if state is not None:
        out.read_status = ReadStatus(state.status)
        out.read_error = state.error_text
        out.read_pages = state.pages
        out.read_seconds = state.seconds
    return out
