"""Gemeinsame Abhängigkeiten der API-Endpunkte (FastAPI ``Depends``)."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.tasks import TaskRepository
from app.db.repositories.uploads import UploadRepository
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry


def get_app_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def get_paperless(request: Request) -> PaperlessClient:
    return cast(PaperlessClient, request.app.state.paperless)


def get_type_registry(request: Request) -> DocumentTypeRegistry:
    return cast(DocumentTypeRegistry, request.app.state.type_registry)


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


def get_read_state_repository(session: Annotated[Session, Depends(get_session)]) -> ReadStateRepository:
    return ReadStateRepository(session)


def get_extraction_repository(session: Annotated[Session, Depends(get_session)]) -> ExtractionRepository:
    return ExtractionRepository(session)
