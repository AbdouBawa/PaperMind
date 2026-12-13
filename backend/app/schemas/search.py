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
    # Aus dem Eingang ergänzt, damit die Oberfläche das Dokument nennen und verlinken kann
    filename: str | None = None
    paperless_doc_id: int | None = None


class SearchOut(BaseModel):
    query: str
    hits: list[SearchHitOut]


class ChatIn(BaseModel):
    question: str


class ChatSourceOut(SearchHitOut):
    n: int  # Nummer im Prompt, so wie die Antwort sie als [n] nennt
    cited: bool


class ChatOut(BaseModel):
    question: str
    answer: str
    model: str
    sources: list[ChatSourceOut]
