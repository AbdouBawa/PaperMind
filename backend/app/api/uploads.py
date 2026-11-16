"""Hochladen von Dateien und Verfolgen des Imports in Paperless."""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.api.deps import (
    get_app_settings,
    get_paperless,
    get_type_registry,
    get_upload_repository,
)
from app.config import Settings
from app.db.models import UploadStatus
from app.db.repositories import UploadRepository
from app.document_types import DEFAULT_DOCUMENT_TYPE, DOCUMENT_TYPES
from app.errors import NotFoundError, PaperlessError, ValidationError
from app.schemas.upload import UploadConfig, UploadOut
from app.services.file_validation import ALLOWED_EXTENSIONS, validate_file
from app.services.paperless import PaperlessClient
from app.services.type_registry import DocumentTypeRegistry
from app.services.upload_status import refresh_upload, refresh_uploads

router = APIRouter(tags=["Uploads"])


@router.get("/uploads/config", response_model=UploadConfig)
async def upload_config(settings: Settings = Depends(get_app_settings)) -> UploadConfig:
    return UploadConfig(
        max_upload_mb=settings.max_upload_mb,
        allowed_extensions=sorted(ALLOWED_EXTENSIONS),
    )


@router.post("/uploads", response_model=UploadOut, status_code=201)
async def create_upload(
    file: UploadFile = File(..., description="PDF, PNG, JPG, JPEG oder TIFF"),
    document_type: str = Form(DEFAULT_DOCUMENT_TYPE, description="Vom Nutzer gewählter Typ"),
    title: str | None = Form(None, description="Optionaler Titel, sonst der Dateiname"),
    settings: Settings = Depends(get_app_settings),
    paperless: PaperlessClient = Depends(get_paperless),
    registry: DocumentTypeRegistry = Depends(get_type_registry),
    uploads: UploadRepository = Depends(get_upload_repository),
) -> UploadOut:
    """Nimmt genau eine Datei an. Mehrere Dateien schickt die Oberfläche einzeln.

    Ablauf: prüfen, Upload speichern, an Paperless weitergeben, Aufgaben-ID merken.
    Schlägt die Weitergabe fehl, bleibt der Upload mit Status ``fehler`` gespeichert.
    """
    if document_type not in DOCUMENT_TYPES:
        raise ValidationError(f"Unbekannter Dokumenttyp: {document_type}")

    # Höchstens ein Byte mehr lesen als erlaubt: genug, um „zu groß“ zu erkennen
    content = await file.read(settings.max_upload_bytes + 1)
    checked = validate_file(file.filename, content, settings.max_upload_bytes)

    # Paperless erlaubt höchstens 128 Zeichen im Titel
    full_title = f"{settings.upload_title_prefix}{(title or '').strip() or checked.stem}"[:128]

    upload = uploads.create(filename=checked.filename, chosen_type=document_type)
    try:
        type_id = await registry.id_for(document_type)
        task_id = await paperless.post_document(
            filename=checked.filename,
            content=checked.content,
            mime_type=checked.mime_type,
            title=full_title,
            document_type_id=type_id,
        )
    except PaperlessError as error:
        upload.status = UploadStatus.FAILED.value
        upload.error_text = error.detail
        uploads.save(upload)
        # Die Oberfläche erfährt, unter welcher ID der gescheiterte Upload gespeichert ist
        error.extra["upload_id"] = upload.id
        raise

    upload.paperless_task_id = task_id
    upload.status = UploadStatus.PROCESSING.value
    return UploadOut.model_validate(uploads.save(upload))


@router.get("/uploads", response_model=list[UploadOut])
async def list_uploads(
    limit: int = Query(20, ge=1, le=100),
    paperless: PaperlessClient = Depends(get_paperless),
    uploads: UploadRepository = Depends(get_upload_repository),
) -> list[UploadOut]:
    """Die neuesten Uploads. Laufende Importe werden dabei mit Paperless abgeglichen."""
    items = await refresh_uploads(uploads.list_recent(limit), paperless, uploads)
    return [UploadOut.model_validate(item) for item in items]


@router.get("/uploads/{upload_id}", response_model=UploadOut)
async def get_upload(
    upload_id: int,
    paperless: PaperlessClient = Depends(get_paperless),
    uploads: UploadRepository = Depends(get_upload_repository),
) -> UploadOut:
    upload = uploads.get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    return UploadOut.model_validate(await refresh_upload(upload, paperless, uploads))
