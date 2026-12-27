"""Chat über die eigenen Dokumente (Meilenstein 2): Suche plus lokales Sprachmodell."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request

from app.db.repositories.uploads import UploadRepository
from app.errors import ValidationError
from app.features.chat.schemas import ChatIn, ChatOut, ChatSourceOut
from app.features.chat.service import ChatService
from app.features.search.schemas import SearchHitOut
from app.web.deps import get_upload_repository

router = APIRouter(tags=["Chat"])


def get_chat_service(request: Request) -> ChatService:
    return cast(ChatService, request.app.state.chat_service)


# Normales ``def``: Suche, Reranker und Sprachmodell blockieren, FastAPI führt es in einem eigenen Thread aus.
@router.post("/chat")
def chat(
    body: ChatIn,
    request: Request,
    service: Annotated[ChatService, Depends(get_chat_service)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
) -> ChatOut:
    question = body.question.strip()
    if not question:
        raise ValidationError("Bitte eine Frage eingeben.")
    if len(question) > 500:
        raise ValidationError("Die Frage ist zu lang (höchstens 500 Zeichen).")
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
