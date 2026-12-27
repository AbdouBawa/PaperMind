"""Einstiegspunkt des PaperMind-Backends.

Start in der Entwicklung (aus dem Ordner ``backend/``)::

    uvicorn app.main:app --port 8001 --reload
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.db.repositories.settings import MODEL_KEY, SettingRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.errors import PaperlessError
from app.features.auth import routes as auth
from app.features.auth.service import AuthService
from app.features.boxes import routes as boxes
from app.features.calendar import routes as calendar
from app.features.chat import routes as chat
from app.features.chat.conversation import ConversationService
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
from app.features.llm.readiness import ModelReadiness
from app.features.persons import routes as persons
from app.features.reading.reader import LmStudioReader, Reader, start_server
from app.features.reading.reading_queue import ReadingQueue
from app.features.records import routes as records
from app.features.records.paperless_sync import PaperlessSync
from app.features.scan_folder import routes as scan_folder
from app.features.scan_folder.watcher import ScanFolder
from app.features.search import routes as search
from app.features.search.embedding import BgeM3Embedder, Embedder
from app.features.search.reranking import CrossEncoderReranker
from app.features.search.service import SearchService
from app.features.splitting import routes as splitting
from app.features.splitting.service import StackService
from app.features.stats import routes as stats
from app.features.tasks import routes as tasks
from app.features.uploads import routes as uploads
from app.features.uploads.handover import PaperlessHandover
from app.features.uploads.intake import Intake
from app.features.uploads.status import refresh_upload
from app.inbox import Inbox
from app.paperless.client import PaperlessClient
from app.paperless.stores import PaperlessNames
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.access import AccessMiddleware
from app.web.access_log import hide_secrets_in_access_log
from app.web.error_handlers import register_error_handlers
from app.web.ui import UiMount

logger = logging.getLogger("papermind")

# Alle Themen mit eigenen Endpunkten
FEATURES = (
    auth,
    health,
    document_types,
    uploads,
    scan_folder,
    splitting,
    documents,
    tasks,
    calendar,
    search,
    chat,
    models,
    extraction,
    persons,
    boxes,
    records,
    stats,
)


def _chosen_model(factory: sessionmaker[Session], default: str) -> str:
    """Das in den Einstellungen gewählte Sprachmodell, sonst das aus ``backend/.env``."""
    with factory() as session:
        return SettingRepository(session).get(MODEL_KEY) or default


def _language_models(
    factory: sessionmaker[Session], settings: Settings, manager: ModelManager
) -> tuple[LmStudioChatModel, LmStudioJsonModel]:
    """Die Modelle für Fragen und Auswertung. Beide stellen vor jeder Anfrage den eingestellten Kontext sicher."""
    prepare = ModelReadiness(manager)
    return (
        LmStudioChatModel(settings.lmstudio_url, _chosen_model(factory, settings.chat_model), prepare=prepare),
        LmStudioJsonModel(settings.lmstudio_url, _chosen_model(factory, settings.extraction_model), prepare=prepare),
    )


def _start_background(app: FastAPI, settings: Settings) -> list[asyncio.Task[None]]:
    """Baut alles auf, was mit Paperless und dem Scan-Ordner arbeitet, und startet die Hintergrundläufe."""
    state = app.state
    inbox = Inbox(settings.inbox_dir)
    state.intake = Intake(state.session_factory, inbox, state.reading_queue)
    state.handover = PaperlessHandover(
        state.session_factory, state.paperless, state.type_registry, inbox, settings.upload_title_prefix
    )
    state.correspondent_lookup = CorrespondentLookup(state.paperless)
    state.paperless_sync = PaperlessSync(
        state.session_factory,
        state.paperless,
        PaperlessNames(state.paperless, state.type_registry),
        lambda upload, repository: refresh_upload(upload, state.paperless, repository),
        settings.upload_title_prefix,
    )
    state.scan_folder = ScanFolder(
        settings.scan_folder,
        state.session_factory,
        state.intake,
        state.handover,
        settings.max_upload_bytes,
        duplex=settings.scan_duplex,
    )
    state.stacks.finish_replacing()
    if not settings.paperless_sync:
        return []
    return [asyncio.create_task(part.run()) for part in (state.paperless_sync, state.handover, state.scan_folder)]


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
        app.state.auth_service = AuthService(app.state.session_factory)
        reranker = CrossEncoderReranker(settings.reranker_model) if settings.reranker_model else None
        app.state.search_service = SearchService(app.state.session_factory, embedder, reranker)
        app.state.model_manager = model_manager or LmStudioModels(
            settings.lmstudio_url,
            settings.reader_model,
            settings.chat_context_length,
            start_server=start_server,
        )
        # Ein Objekt für beide Wege, damit die Modellwahl für beide gilt
        own_chat, own_json = _language_models(app.state.session_factory, settings, app.state.model_manager)
        language_model, json_model = chat_model or own_chat, extraction_model or own_json
        app.state.chat_service = ChatService(app.state.search_service, language_model, settings.chat_top_k)
        app.state.conversation_service = ConversationService(
            app.state.session_factory, app.state.search_service, language_model, settings.chat_top_k
        )
        app.state.model_idle = ModelIdleWatcher(
            app.state.session_factory, app.state.model_manager, settings.model_idle_minutes
        )
        app.state.extraction_service = ExtractionService(
            app.state.session_factory,
            json_model,
            settings.extraction_max_chars,
            settings.paperless_auto_write,
        )
        app.state.extraction_service.apply_missing_records()
        app.state.extraction_service.apply_missing_tasks()
        app.state.stacks = StackService(app.state.session_factory, Inbox(settings.inbox_dir), json_model)
        # Lesen nach dem Upload: ein Hintergrund-Thread, Unfertiges vom letzten Lauf wird neu eingereiht
        app.state.reading_queue = None
        if settings.read_after_upload:
            app.state.reading_queue = ReadingQueue(
                app.state.session_factory,
                reader or LmStudioReader(settings.reader_model, settings.lmstudio_url),
                app.state.search_service,
                settings.inbox_dir,
                app.state.extraction_service if settings.extract_after_read else None,
                stacks=app.state.stacks,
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

        # Fehlende Dokumenttypen in Paperless anlegen. Ist Paperless beim Start nicht
        # erreichbar, läuft das Backend trotzdem und holt den Abgleich später nach.
        app.state.type_registry = DocumentTypeRegistry(app.state.paperless)
        try:
            await app.state.type_registry.sync()
        except PaperlessError as error:
            logger.warning("Dokumenttypen noch nicht abgeglichen: %s", error.detail)

        background = _start_background(app, settings)

        yield

        for task in background:
            task.cancel()
        await asyncio.gather(*background, return_exceptions=True)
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
        # Lägen außerhalb von /api
        redoc_url=None,
        swagger_ui_oauth2_redirect_url=None,
    )
    register_error_handlers(app)
    app.add_middleware(AccessMiddleware)

    api = APIRouter(prefix="/api")
    for feature in FEATURES:
        api.include_router(feature.router)
    app.include_router(api)
    app.router.routes.append(UiMount(settings.frontend_dist))
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# httpx protokolliert sonst jede einzelne Anfrage an Paperless
logging.getLogger("httpx").setLevel(logging.WARNING)
hide_secrets_in_access_log()

app = create_app()
