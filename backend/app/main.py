"""Einstiegspunkt des PaperMind-Backends.

Start in der Entwicklung (aus dem Ordner ``backend/``)::

    uvicorn app.main:app --port 8001 --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.config import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory, init_db
from app.errors import PaperlessError
from app.features.chat import routes as chat
from app.features.chat.service import ChatModel, ChatService, LmStudioChatModel
from app.features.document_types import routes as document_types
from app.features.documents import routes as documents
from app.features.documents.lookups import CorrespondentLookup
from app.features.extraction import routes as extraction
from app.features.extraction.model import JsonModel, LmStudioJsonModel
from app.features.extraction.service import ExtractionService
from app.features.health import routes as health
from app.features.llm import routes as models
from app.features.llm.model_choice import LmStudioModels, ModelManager
from app.features.llm.model_idle import ModelIdleWatcher
from app.features.persons import routes as persons
from app.features.reading.reader import LmStudioReader, Reader
from app.features.reading.reading_queue import ReadingQueue
from app.features.search import routes as search
from app.features.search.embedding import BgeM3Embedder, Embedder
from app.features.search.reranking import CrossEncoderReranker
from app.features.search.service import SearchService
from app.features.stats import routes as stats
from app.features.tasks import routes as tasks
from app.features.uploads import routes as uploads
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.error_handlers import register_error_handlers

logger = logging.getLogger("papermind")


def create_app(
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    reader: Reader | None = None,
    chat_model: ChatModel | None = None,
    extraction_model: JsonModel | None = None,
    model_manager: ModelManager | None = None,
) -> FastAPI:
    """Baut die Anwendung. Tests übergeben eigene Einstellungen und unechte Modelle."""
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
        app.state.extraction_service.assign_missing_persons()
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
    api.include_router(persons.router)
    api.include_router(stats.router)
    app.include_router(api)
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# httpx protokolliert sonst jede einzelne Anfrage an Paperless
logging.getLogger("httpx").setLevel(logging.WARNING)

app = create_app()
