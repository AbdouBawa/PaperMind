"""Zustandsbericht: Läuft das Backend, ist Paperless erreichbar?"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.errors import PaperlessError
from app.features.health.schemas import HealthResponse, PaperlessHealth
from app.paperless.client import PaperlessClient
from app.web.deps import get_paperless

router = APIRouter(tags=["Zustand"])


@router.get("/health")
async def health(paperless: Annotated[PaperlessClient, Depends(get_paperless)]) -> HealthResponse:
    """Antwortet immer mit 200, solange das Backend selbst läuft.

    Ob Paperless erreichbar ist, steht im Feld ``paperless.reachable``.
    """
    try:
        version = await paperless.ping()
    except PaperlessError as error:
        return HealthResponse(
            status="ok",
            paperless=PaperlessHealth(reachable=False, detail=error.detail),
        )
    return HealthResponse(status="ok", paperless=PaperlessHealth(reachable=True, version=version))
