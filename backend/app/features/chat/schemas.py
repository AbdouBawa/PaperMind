"""Formate für den Chat."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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


class ChatMessageIn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=10_000)


class ConversationIn(BaseModel):
    question: str
    # Bisheriges Gespräch, älteste zuerst. Das Backend nutzt nur die letzten Nachrichten und speichert nichts
    history: list[ChatMessageIn] = Field(default=[], max_length=50)
    # Nur dieses Dokument befragen
    upload_id: int | None = Field(default=None, ge=1)


class ChatDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    upload_id: int
    title: str
    filename: str
    paperless_doc_id: int | None
    place: str | None
