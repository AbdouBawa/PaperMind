"""Einstiegspunkt des PaperMind-Backends.

Start in der Entwicklung (aus dem Ordner ``backend/``)::

    uvicorn app.main:app --port 8001 --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api import health
from app.config import Settings, get_settings
from app.errors import register_error_handlers
from app.services.paperless import PaperlessClient

logger = logging.getLogger("papermind")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Baut die Anwendung. Tests übergeben eigene Einstellungen."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.paperless = PaperlessClient(
            settings.paperless_url,
            settings.paperless_api_token.get_secret_value(),
            timeout=settings.paperless_timeout_seconds,
        )
        if not settings.paperless_api_token.get_secret_value():
            logger.warning("Kein PAPERLESS_API_TOKEN gesetzt. Bitte backend/.env anlegen.")
        yield
        await app.state.paperless.aclose()

    app = FastAPI(
        title="PaperMind",
        description="Backend für PaperMind. Vermittelt zwischen Oberfläche und Paperless-ngx.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    register_error_handlers(app)

    api = APIRouter(prefix="/api")
    api.include_router(health.router)
    app.include_router(api)
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# httpx protokolliert sonst jede einzelne Anfrage an Paperless
logging.getLogger("httpx").setLevel(logging.WARNING)

app = create_app()
