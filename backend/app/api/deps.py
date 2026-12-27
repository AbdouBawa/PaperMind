"""Gemeinsame Abhängigkeiten der API-Endpunkte (FastAPI ``Depends``)."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.repositories import ExtractionRepository, ReadStateRepository, TaskRepository, UploadRepository
from app.services.chat import ChatService
from app.services.extraction import ExtractionService
from app.services.lookups import CorrespondentLookup
from app.services.paperless import PaperlessClient
from app.services.reading_queue import ReadingQueue
from app.services.search import SearchService
from app.services.type_registry import DocumentTypeRegistry


def get_app_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def get_paperless(request: Request) -> PaperlessClient:
    return cast(PaperlessClient, request.app.state.paperless)


def get_type_registry(request: Request) -> DocumentTypeRegistry:
    return cast(DocumentTypeRegistry, request.app.state.type_registry)


def get_correspondent_lookup(request: Request) -> CorrespondentLookup:
    return cast(CorrespondentLookup, request.app.state.correspondent_lookup)


def get_session(request: Request) -> Iterator[Session]:
    """Eine Datenbanksitzung pro Anfrage, wird danach geschlossen."""
    session: Session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_upload_repository(session: Annotated[Session, Depends(get_session)]) -> UploadRepository:
    return UploadRepository(session)


def get_task_repository(session: Annotated[Session, Depends(get_session)]) -> TaskRepository:
    return TaskRepository(session)


def get_search_service(request: Request) -> SearchService:
    return cast(SearchService, request.app.state.search_service)


def get_read_state_repository(session: Annotated[Session, Depends(get_session)]) -> ReadStateRepository:
    return ReadStateRepository(session)


def get_reading_queue(request: Request) -> ReadingQueue | None:
    """``None``, wenn das Lesen nach dem Upload aus ist (Einstellung ``READ_AFTER_UPLOAD``, in Tests aus)."""
    return cast(ReadingQueue | None, request.app.state.reading_queue)


def get_chat_service(request: Request) -> ChatService:
    return cast(ChatService, request.app.state.chat_service)


def get_extraction_service(request: Request) -> ExtractionService:
    return cast(ExtractionService, request.app.state.extraction_service)


def get_extraction_repository(session: Annotated[Session, Depends(get_session)]) -> ExtractionRepository:
    return ExtractionRepository(session)
