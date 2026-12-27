"""Zustandsbericht: Läuft das Backend, sind Paperless und LM Studio erreichbar?"""

import asyncio
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.errors import AppError, PaperlessError
from app.features.health.schemas import AiHealth, HealthResponse, PaperlessHealth
from app.paperless.client import PaperlessClient
from app.web.deps import get_paperless

# Die Kopfzeile und das Startskript warten nicht auf ein hängendes LM Studio
AI_TIMEOUT = 1.0

router = APIRouter(tags=["Zustand"])


@router.get("/health")
async def health(request: Request, paperless: Annotated[PaperlessClient, Depends(get_paperless)]) -> HealthResponse:
    """Antwortet immer mit 200, solange das Backend selbst läuft.

    Ob Paperless und die KI erreichbar sind, steht in ``paperless.reachable`` und ``ai.reachable``.
    """
    paperless_state, ai_state = await asyncio.gather(
        _paperless(paperless), _ai(request.app.state.model_manager.list_models)
    )
    return HealthResponse(status="ok", paperless=paperless_state, ai=ai_state)


async def _paperless(paperless: PaperlessClient) -> PaperlessHealth:
    try:
        return PaperlessHealth(reachable=True, version=await paperless.ping())
    except PaperlessError as error:
        return PaperlessHealth(reachable=False, detail=error.detail)


async def _ai(list_models: Callable[[], object]) -> AiHealth:
    try:
        await asyncio.wait_for(asyncio.to_thread(list_models), AI_TIMEOUT)
    except (AppError, TimeoutError):
        return AiHealth(reachable=False)
    return AiHealth(reachable=True)
