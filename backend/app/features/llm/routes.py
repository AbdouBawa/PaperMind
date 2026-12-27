"""Modellwahl: welches Chat-Modell Chat und Auswertung nutzen, und Auswerfen der Modelle (LM Studio).

Die Wahl bleibt gespeichert und geht nach einem Neustart vor ``CHAT_MODEL`` und ``EXTRACTION_MODEL``.
"""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.repositories.settings import MODEL_KEY, SettingRepository
from app.errors import AppError, ValidationError
from app.features.llm.model_choice import ModelManager
from app.features.llm.model_idle import is_busy, switch_lock
from app.web.deps import get_session

router = APIRouter(tags=["Modelle"])


class ModelEntry(BaseModel):
    name: str
    loaded: bool


class ModelsOut(BaseModel):
    current: str
    available: list[ModelEntry]


class ModelIn(BaseModel):
    model: str


class BusyError(AppError):
    status_code = 409
    code = "models_busy"


def _manager(request: Request) -> ModelManager:
    return cast(ModelManager, request.app.state.model_manager)


def _out(request: Request, manager: ModelManager) -> ModelsOut:
    return ModelsOut(
        current=request.app.state.chat_service.model_name,
        available=[ModelEntry(name=m.name, loaded=m.loaded) for m in manager.list_models()],
    )


def _ensure_idle(session: Session) -> None:
    """Modelle nicht wechseln oder auswerfen, solange gelesen oder ausgewertet wird."""
    if is_busy(session):
        raise BusyError("Es wird gerade gelesen oder ausgewertet. Bitte warten, bis das fertig ist.")


@router.get("/models")
def get_models(request: Request, manager: Annotated[ModelManager, Depends(_manager)]) -> ModelsOut:
    return _out(request, manager)


@router.post("/models/start")
def start_models(request: Request, manager: Annotated[ModelManager, Depends(_manager)]) -> ModelsOut:
    """Startet LM Studio, ohne ein Modell zu laden. Läuft es schon, ändert sich nichts."""
    manager.start()
    return _out(request, manager)


@router.put("/models")
def set_model(
    body: ModelIn,
    request: Request,
    manager: Annotated[ModelManager, Depends(_manager)],
    session: Annotated[Session, Depends(get_session)],
) -> ModelsOut:
    if not switch_lock.acquire(blocking=False):
        raise BusyError("Es wird gerade ein Modell geladen oder ausgeworfen. Bitte kurz warten.")
    try:
        models = {m.name: m for m in manager.list_models()}
        if body.model not in models:
            raise ValidationError("Dieses Modell gibt es in LM Studio nicht.")
        if not models[body.model].loaded:
            _ensure_idle(session)
            manager.activate(body.model)  # lädt mit festem Kontext und wirft das bisherige Chat-Modell aus
        request.app.state.chat_service.set_model(body.model)
        request.app.state.extraction_service.set_model(body.model)
        SettingRepository(session).set(MODEL_KEY, body.model)
        request.app.state.model_idle.touch()
        return _out(request, manager)
    finally:
        switch_lock.release()


@router.post("/models/eject")
def eject_models(
    request: Request,
    manager: Annotated[ModelManager, Depends(_manager)],
    session: Annotated[Session, Depends(get_session)],
) -> ModelsOut:
    if not switch_lock.acquire(blocking=False):
        raise BusyError("Es wird gerade ein Modell geladen oder ausgeworfen. Bitte kurz warten.")
    try:
        _ensure_idle(session)
        manager.eject()
        request.app.state.model_idle.mark_ejected()
        return _out(request, manager)
    finally:
        switch_lock.release()
