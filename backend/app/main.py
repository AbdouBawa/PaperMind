"""Einstiegspunkt des PaperMind-Backends.

Start in der Entwicklung (aus dem Ordner ``backend/``)::

    uvicorn app.main:app --port 8001 --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api import chat, document_types, documents, extraction, health, models, search, stats, tasks, uploads
from app.config import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory, init_db
from app.errors import PaperlessError, register_error_handlers
from app.services.embedding import BgeM3Embedder, Embedder
from app.services.extraction import ExtractionService, JsonModel, LmStudioJsonModel
from app.services.chat import ChatModel, ChatService, LmStudioChatModel
from app.services.lookups import CorrespondentLookup
from app.services.model_choice import LmStudioModels, ModelManager
from app.services.model_idle import ModelIdleWatcher
from app.services.paperless import PaperlessClient
from app.services.reading import LmStudioReader, Reader
from app.services.reading_queue import ReadingQueue
from app.services.reranking import CrossEncoderReranker
from app.services.search import SearchService
from app.services.type_registry import DocumentTypeRegistry

logger = logging.getLogger("papermind")


def create_app(
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    reader: Reader | None = None,
    chat_model: ChatModel | None = None,
    extraction_model: JsonModel | None = None,
    model_manager: ModelManager | None = None,
) -> FastAPI:
    """Baut die Anwendung. Tests übergeben eigene Einstellungen und unechte Modelle (Embedder, Leser, Chat, Extraktion)."""
    settings = settings or get_settings()
    # BGE-M3 wird erst bei der ersten Suche geladen, nicht beim Start
    embedder = embedder or BgeM3Embedder()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings

        # Eigene Datenbank
        engine = create_db_engine(settings.database_url)
        init_db(engine)
        app.state.session_factory = create_session_factory(engine)
        reranker = CrossEncoderReranker(settings.reranker_model) if settings.reranker_model else None
        app.state.search_service = SearchService(app.state.session_factory, embedder, reranker)
        app.state.chat_service = ChatService(
            app.state.search_service,
            chat_model or LmStudioChatModel(settings.lmstudio_url, settings.chat_model),
            settings.chat_top_k,
        )
        app.state.model_manager = model_manager or LmStudioModels(
            settings.lmstudio_url, settings.reader_model, settings.chat_context_length
        )
        app.state.model_idle = ModelIdleWatcher(
            app.state.session_factory, app.state.model_manager, settings.model_idle_minutes
        )
        app.state.extraction_service = ExtractionService(
            app.state.session_factory,
            extraction_model or LmStudioJsonModel(settings.lmstudio_url, settings.extraction_model),
            settings.extraction_max_chars,
        )
        # Lesen nach dem Upload: ein Hintergrund-Thread, Unfertiges vom letzten Lauf wird neu eingereiht
        app.state.reading_queue = None
        if settings.read_after_upload:
            app.state.reading_queue = ReadingQueue(
                app.state.session_factory,
                reader or LmStudioReader(settings.reader_model),
                app.state.search_service,
                settings.inbox_dir,
                app.state.extraction_service if settings.extract_after_read else None,
            )
            app.state.reading_queue.start()

        app.state.model_idle.start()

        # Verbindung zu Paperless
        app.state.paperless = PaperlessClient(
            settings.paperless_url,
            settings.paperless_api_token.get_secret_value(),
            timeout=settings.paperless_timeout_seconds,
        )
        if not settings.paperless_api_token.get_secret_value():
            logger.warning("Kein PAPERLESS_API_TOKEN gesetzt. Bitte backend/.env anlegen.")
        app.state.correspondent_lookup = CorrespondentLookup(app.state.paperless)

        # Fehlende Dokumenttypen in Paperless anlegen. Ist Paperless beim Start nicht
        # erreichbar, läuft das Backend trotzdem und holt den Abgleich später nach.
        app.state.type_registry = DocumentTypeRegistry(app.state.paperless)
        try:
            await app.state.type_registry.sync()
        except PaperlessError as error:
            logger.warning("Dokumenttypen noch nicht abgeglichen: %s", error.detail)

        yield

        app.state.model_idle.stop()
        if app.state.reading_queue is not None:
            app.state.reading_queue.stop()
        await app.state.paperless.aclose()
        engine.dispose()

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
    api.include_router(document_types.router)
    api.include_router(uploads.router)
    api.include_router(documents.router)
    api.include_router(tasks.router)
    api.include_router(search.router)
    api.include_router(chat.router)
    api.include_router(models.router)
    api.include_router(extraction.router)
    api.include_router(stats.router)
    app.include_router(api)
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# httpx protokolliert sonst jede einzelne Anfrage an Paperless
logging.getLogger("httpx").setLevel(logging.WARNING)

app = create_app()
