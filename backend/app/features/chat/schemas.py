"""Formate für den Chat."""

from pydantic import BaseModel

from app.features.search.schemas import SearchHitOut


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
