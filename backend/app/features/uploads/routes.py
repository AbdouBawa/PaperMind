"""Hochladen von Dateien und Verfolgen des Imports in Paperless."""

import asyncio
import logging
from functools import partial
from typing import Annotated, cast

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import ReadStatus, UploadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.document_types import DOCUMENT_TYPES
from app.errors import NotFoundError, PaperlessError, ValidationError
from app.features.reading.reading_queue import ReadingQueue
from app.features.uploads.file_validation import ALLOWED_EXTENSIONS, validate_file
from app.features.uploads.handover import PaperlessHandover
from app.features.uploads.intake import Intake
from app.features.uploads.schemas import UploadConfig, UploadOut, upload_out
from app.features.uploads.status import refresh_upload, refresh_uploads
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.deps import (
    get_app_settings,
    get_extraction_repository,
    get_paperless,
    get_read_state_repository,
    get_session,
    get_type_registry,
    get_upload_repository,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Uploads"])


def get_reading_queue(request: Request) -> ReadingQueue | None:
    """``None``, wenn das Lesen nach dem Upload aus ist (Einstellung ``READ_AFTER_UPLOAD``, in Tests aus)."""
    return cast(ReadingQueue | None, request.app.state.reading_queue)


def get_intake(request: Request) -> Intake:
    return cast(Intake, request.app.state.intake)


def get_handover(request: Request) -> PaperlessHandover:
    return cast(PaperlessHandover, request.app.state.handover)


@router.get("/uploads/config")
async def upload_config(settings: Annotated[Settings, Depends(get_app_settings)]) -> UploadConfig:
    return UploadConfig(
        max_upload_mb=settings.max_upload_mb,
        allowed_extensions=list(ALLOWED_EXTENSIONS),
    )


@router.post("/uploads", status_code=201)
async def create_upload(
    file: Annotated[UploadFile, File(description="PDF, PNG, JPG, JPEG oder TIFF")],
    response: Response,
    settings: Annotated[Settings, Depends(get_app_settings)],
    intake: Annotated[Intake, Depends(get_intake)],
    handover: Annotated[PaperlessHandover, Depends(get_handover)],
    session: Annotated[Session, Depends(get_session)],
    document_type: Annotated[str | None, Form(description="Vom Nutzer gewählter Typ, leer = KI entscheidet")] = None,
    title: Annotated[str | None, Form(description="Optionaler Titel, sonst der Dateiname")] = None,
) -> UploadOut:
    """Nimmt genau eine Datei an. Mehrere Dateien schickt die Oberfläche einzeln.

    Ablauf: prüfen, im Eingang sichern, an Paperless weitergeben. Gelesen wird im Hintergrund (``read_status``), wenn
    ``READ_AFTER_UPLOAD`` an ist. Ist Paperless aus, bleibt der Upload auf ``hochgeladen`` und wird später von selbst
    übergeben. Lehnt Paperless ab, bleibt er mit Status ``fehler`` gespeichert. Gibt es die Datei schon, kommt der
    frühere Upload zurück (200, ``duplicate``).
    """
    if document_type and document_type not in DOCUMENT_TYPES:
        raise ValidationError(f"Unbekannter Dokumenttyp: {document_type}")

    # Höchstens ein Byte mehr lesen als erlaubt: genug, um „zu groß“ zu erkennen
    content = await file.read(settings.max_upload_bytes + 1)
    checked = validate_file(file.filename, content, settings.max_upload_bytes)

    own_title = (title or "").strip()[:128] or None
    accept = partial(intake.accept, checked, chosen_type=document_type or None, chosen_title=own_title)
    accepted = await asyncio.to_thread(accept)
    if accepted.duplicate and await handover.forget_deleted(accepted.upload_id):
        accepted = await asyncio.to_thread(accept)
    if accepted.duplicate:
        response.status_code = 200
        return _current(session, accepted.upload_id).model_copy(update={"duplicate": True})
    try:
        await handover.hand_over(accepted.upload_id)
    except PaperlessError as error:
        current = _current(session, accepted.upload_id)
        if current.status == UploadStatus.UPLOADED:
            logger.warning("Upload %s wartet auf Paperless: %s", accepted.upload_id, error.detail)
            return current
        # Die Oberfläche erfährt, unter welcher ID der gescheiterte Upload gespeichert ist
        error.extra["upload_id"] = accepted.upload_id
        raise
    return _current(session, accepted.upload_id)


def _current(session: Session, upload_id: int) -> UploadOut:
    """Stand eines Uploads, frisch aus der Datenbank: Andere Sitzungen haben ihn gerade geändert."""
    session.expire_all()
    upload = UploadRepository(session).get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    return upload_out(upload, ReadStateRepository(session).get(upload_id), ExtractionRepository(session).get(upload_id))


@router.post("/uploads/{upload_id}/retry")
def retry_upload(
    upload_id: int,
    intake: Annotated[Intake, Depends(get_intake)],
    session: Annotated[Session, Depends(get_session)],
) -> UploadOut:
    """Wiederholt den Schritt, an dem ein Upload gescheitert ist: Übergabe an Paperless, Lesen oder Auswerten."""
    intake.retry(upload_id)
    return _current(session, upload_id)


@router.get("/uploads")
async def list_uploads(
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    states: Annotated[ReadStateRepository, Depends(get_read_state_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[UploadOut]:
    """Die neuesten Uploads. Laufende Importe werden dabei mit Paperless abgeglichen."""
    items = await refresh_uploads(uploads.list_recent(limit), paperless, uploads)
    ids = [item.id for item in items]
    by_id, extracted = states.get_many(ids), extractions.get_many(ids)
    return [upload_out(item, by_id.get(item.id), extracted.get(item.id)) for item in items]


@router.get("/uploads/{upload_id}")
async def get_upload(
    upload_id: int,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    states: Annotated[ReadStateRepository, Depends(get_read_state_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
) -> UploadOut:
    upload = uploads.get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    return upload_out(
        await refresh_upload(upload, paperless, uploads), states.get(upload_id), extractions.get(upload_id)
    )


@router.post("/uploads/{upload_id}/read")
async def read_upload(
    upload_id: int,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    states: Annotated[ReadStateRepository, Depends(get_read_state_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
    reading: Annotated[ReadingQueue | None, Depends(get_reading_queue)],
) -> UploadOut:
    """Liest einen Upload (erneut) für Suche und Chat, z. B. ältere Uploads oder nach einem Lesefehler.

    Liegt die Datei nicht mehr im Eingang, holt das Backend das Original aus Paperless (nur lesen).
    """
    upload = uploads.get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    if reading is None:
        raise ValidationError("Das Lesen ist ausgeschaltet (Einstellung READ_AFTER_UPLOAD).")
    if upload.status == UploadStatus.FAILED.value:
        raise ValidationError("Der Import in Paperless ist gescheitert, darum wird das Dokument nicht gelesen.")
    if upload.status in (UploadStatus.TO_SPLIT.value, UploadStatus.SPLIT.value, UploadStatus.REPLACED.value):
        raise ValidationError("Gelesen werden nur die einzelnen Dokumente dieser Datei.")
    state = states.get(upload_id)
    if state is not None and state.status in (ReadStatus.WAITING.value, ReadStatus.READING.value):
        return upload_out(upload, state, extractions.get(upload_id))
    if not reading.has_file(upload_id):
        upload = await refresh_upload(upload, paperless, uploads)
        if upload.paperless_doc_id is None:
            raise ValidationError("Die Datei liegt weder im Eingang noch in Paperless. Bitte neu hochladen.")
        async with paperless.stream_document_file(upload.paperless_doc_id, "download", original=True) as response:
            content = await response.aread()
        reading.store(upload_id, upload.filename, content)
    reading.enqueue(upload_id)
    # ``enqueue`` schreibt in einer eigenen Sitzung, darum frisch lesen (sonst käme der alte Stand zurück)
    return upload_out(upload, states.refreshed(upload_id), extractions.get(upload_id))


@router.post("/documents/{document_id}/read")
async def read_paperless_document(
    document_id: int,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    states: Annotated[ReadStateRepository, Depends(get_read_state_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
    reading: Annotated[ReadingQueue | None, Depends(get_reading_queue)],
) -> UploadOut:
    """Liest ein Dokument, das nicht über PaperMind kam (z. B. die Musterbescheide), für Suche und Chat.

    In Paperless wird nichts geändert: Das Backend lädt nur das Original herunter. Es entsteht ein Eintrag in der
    eigenen Upload-Tabelle mit der Paperless-ID. Ausgewertet wird nicht automatisch (nachholen mit
    ``POST /api/uploads/{id}/extract``). Kam das Dokument schon über PaperMind, wird dieser Upload gelesen.
    """
    if reading is None:
        raise ValidationError("Das Lesen ist ausgeschaltet (Einstellung READ_AFTER_UPLOAD).")
    existing = uploads.find_by_paperless_id(document_id)
    if existing is not None:
        state = states.get(existing.id)
        if state is not None and state.status in (
            ReadStatus.WAITING.value,
            ReadStatus.READING.value,
            ReadStatus.DONE.value,
        ):
            return upload_out(existing, state, extractions.get(existing.id))
        upload = existing
    elif uploads.is_replaced(document_id):
        # Sonst stünde derselbe Text doppelt in der Suche, hier und in den neuen Dokumenten
        raise ValidationError("Dieses Dokument wurde geteilt oder verbunden, es gelten die neuen Dokumente.")
    else:
        raw = await paperless.get_document(document_id)  # 404, wenn es das Dokument nicht gibt
        type_name = await registry.name_for(raw.get("document_type"))
        upload = uploads.create_from_paperless(
            filename=raw.get("original_file_name") or f"paperless-{document_id}.pdf",
            chosen_type=type_name if type_name in DOCUMENT_TYPES else None,
            paperless_doc_id=document_id,
        )
    if not reading.has_file(upload.id):
        async with paperless.stream_document_file(document_id, "download", original=True) as response:
            content = await response.aread()
        reading.store(upload.id, upload.filename, content)
    reading.enqueue(upload.id, extract=existing is not None)
    return upload_out(upload, states.refreshed(upload.id), extractions.get(upload.id))
