"""Chat über die eigenen Dokumente und Aufgaben: einfache Frage (M2) und Gespräch mit Werkzeugen (F10)."""

import json
from collections.abc import Iterator
from dataclasses import asdict
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.db.repositories.uploads import UploadRepository
from app.errors import ValidationError
from app.features.chat.conversation import ConversationService, Message
from app.features.chat.schemas import ChatDocumentOut, ChatIn, ChatOut, ChatSourceOut, ConversationIn
from app.features.chat.service import ChatService
from app.features.search.schemas import SearchHitOut
from app.web.deps import get_upload_repository

router = APIRouter(tags=["Chat"])


def get_chat_service(request: Request) -> ChatService:
    return cast(ChatService, request.app.state.chat_service)


def get_conversation_service(request: Request) -> ConversationService:
    return cast(ConversationService, request.app.state.conversation_service)


def _checked(question: str) -> str:
    question = question.strip()
    if not question:
        raise ValidationError("Bitte eine Frage eingeben.")
    if len(question) > 500:
        raise ValidationError("Die Frage ist zu lang (höchstens 500 Zeichen).")
    return question


# Normales ``def``: Suche, Reranker und Sprachmodell blockieren, FastAPI führt es in einem eigenen Thread aus.
@router.post("/chat")
def chat(
    body: ChatIn,
    request: Request,
    service: Annotated[ChatService, Depends(get_chat_service)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
) -> ChatOut:
    question = _checked(body.question)
    request.app.state.model_idle.touch()
    result = service.ask(question)
    request.app.state.model_idle.touch()
    sources = []
    for n, hit in enumerate(result.hits, start=1):
        upload = uploads.get(hit.upload_id)
        sources.append(
            ChatSourceOut(
                **SearchHitOut.model_validate(hit).model_dump(exclude={"filename", "paperless_doc_id"}),
                filename=upload.filename if upload else None,
                paperless_doc_id=upload.paperless_doc_id if upload else None,
                n=n,
                cited=n in result.cited,
            )
        )
    return ChatOut(question=question, answer=result.answer, model=service.model_name, sources=sources)


@router.post("/chat/stream", response_class=StreamingResponse)
def converse(
    body: ConversationIn,
    request: Request,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> StreamingResponse:
    """Antwort als Datenstrom: je Zeile ein JSON-Ereignis (NDJSON), das letzte ist ``done`` oder ``error``."""
    question = _checked(body.question)
    scope = service.document(body.upload_id) if body.upload_id is not None else None
    history = [Message(message.role, message.text) for message in body.history]
    idle = request.app.state.model_idle

    def lines() -> Iterator[str]:
        idle.touch()
        for event in service.ask(question, history, scope=scope):
            yield json.dumps({"type": event.type, **asdict(event)}, ensure_ascii=False, default=str) + "\n"
        idle.touch()

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})


@router.get("/chat/documents/{upload_id}")
def chat_document(
    upload_id: int, service: Annotated[ConversationService, Depends(get_conversation_service)]
) -> ChatDocumentOut:
    """Das Dokument, auf das ein Gespräch beschränkt ist („Im Chat befragen“)."""
    return ChatDocumentOut.model_validate(service.document(upload_id))
