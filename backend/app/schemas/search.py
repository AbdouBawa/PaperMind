"""Formate für die Suche."""

from pydantic import BaseModel, ConfigDict


class SearchHitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_id: int
    upload_id: int
    text: str
    headings: list[str]
    pages: list[int]
    # Seite -> Rahmen [links, oben, rechts, unten] als Anteil 0..1, Ursprung oben links
    boxes: dict[int, list[list[float]]]
    is_contact: bool
    score: float


class SearchOut(BaseModel):
    query: str
    hits: list[SearchHitOut]
