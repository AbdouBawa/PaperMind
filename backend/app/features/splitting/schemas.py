"""Datenformate für Stapel (F04)."""

from pydantic import BaseModel, ConfigDict

from app.db.models import UploadStatus


class PageStartOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page: int
    new: bool
    sure: bool
    reason: str


class StackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    upload_id: int
    filename: str
    status: UploadStatus
    pages: int
    blank: list[int]
    starts: list[PageStartOut]
    next_id: int | None
    next_filename: str | None


class SplitIn(BaseModel):
    # Seiten, mit denen ein neues Dokument beginnt. Seite 1 zählt immer
    starts: list[int]


class MergeIn(BaseModel):
    with_upload_id: int


class DocumentsOut(BaseModel):
    upload_ids: list[int]
