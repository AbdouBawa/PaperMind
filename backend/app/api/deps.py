"""Gemeinsame Abhängigkeiten der API-Endpunkte (FastAPI ``Depends``)."""

from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.repositories import TaskRepository, UploadRepository
from app.services.lookups import CorrespondentLookup
from app.services.paperless import PaperlessClient
from app.services.search import SearchService
from app.services.type_registry import DocumentTypeRegistry


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_paperless(request: Request) -> PaperlessClient:
    return request.app.state.paperless


def get_type_registry(request: Request) -> DocumentTypeRegistry:
    return request.app.state.type_registry


def get_correspondent_lookup(request: Request) -> CorrespondentLookup:
    return request.app.state.correspondent_lookup


def get_session(request: Request) -> Iterator[Session]:
    """Eine Datenbanksitzung pro Anfrage, wird danach geschlossen."""
    session: Session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_upload_repository(session: Session = Depends(get_session)) -> UploadRepository:
    return UploadRepository(session)


def get_task_repository(session: Session = Depends(get_session)) -> TaskRepository:
    return TaskRepository(session)


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service
