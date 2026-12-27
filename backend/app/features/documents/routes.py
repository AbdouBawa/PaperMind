"""Dokumente aus Paperless: Liste, Detail, Datei und Änderungen.

Alle Zugriffe laufen über das Backend. Der Browser sieht weder die Adresse von
Paperless noch den Token, auch nicht bei Vorschau und Download.
"""

from collections.abc import AsyncIterator
from contextlib import AsyncExitStack
from datetime import date
from typing import Annotated, Any, cast

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import ChangeSource
from app.db.repositories.changes import ChangeRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.document_types import DOCUMENT_TYPES
from app.errors import NotFoundError, ValidationError
from app.features.documents.catalog import (
    DocumentCatalog,
    DocumentFilter,
    DocumentGrouping,
    DocumentSort,
    arrange,
    senders_of,
)
from app.features.documents.lookups import CorrespondentLookup
from app.features.documents.schemas import DocumentGroupOut, DocumentOut, DocumentPage, DocumentUpdate, SenderOut
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.deps import get_app_settings, get_paperless, get_session, get_type_registry

router = APIRouter(tags=["Dokumente"])


def get_catalog(
    request: Request,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    session: Annotated[Session, Depends(get_session)],
) -> DocumentCatalog:
    lookup = cast(CorrespondentLookup, request.app.state.correspondent_lookup)
    return DocumentCatalog(paperless, registry, lookup, session)


Catalog = Annotated[DocumentCatalog, Depends(get_catalog)]


@router.get("/documents")
async def list_documents(
    catalog: Catalog,
    q: Annotated[str | None, Query(description="Suche in Titel und Inhalt")] = None,
    type_name: Annotated[str | None, Query(alias="type", description="Name eines Dokumenttyps")] = None,
    person_id: Annotated[int | None, Query(description="ID einer Person")] = None,
    without_person: Annotated[bool, Query(description="Nur Dokumente ohne Person")] = False,
    sender: Annotated[str | None, Query(description="Name des Absenders, Groß/Klein zählt nicht")] = None,
    without_sender: Annotated[bool, Query(description="Nur Dokumente ohne Absender")] = False,
    date_from: Annotated[date | None, Query(description="Dokumentdatum ab (einschließlich)")] = None,
    date_to: Annotated[date | None, Query(description="Dokumentdatum bis (einschließlich)")] = None,
    sort: Annotated[DocumentSort, Query()] = DocumentSort.CREATED_DESC,
    group: Annotated[DocumentGrouping | None, Query(description="Gleiche Dokumente zusammenlegen")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DocumentPage:
    if type_name and type_name not in DOCUMENT_TYPES:
        raise ValidationError(f"Unbekannter Dokumenttyp: {type_name}")
    if date_from and date_to and date_from > date_to:
        raise ValidationError("Der Zeitraum ist ungültig: „von“ liegt nach „bis“.")
    wanted = DocumentFilter(type_name, person_id, without_person, sender, without_sender, date_from, date_to)
    found = [document for document in await catalog.find(q) if wanted.matches(document)]
    listing = arrange(found, sort=sort, group=group, page=page, page_size=page_size, person_id=person_id)
    return DocumentPage(
        count=listing.count,
        documents=listing.documents,
        page=page,
        page_size=page_size,
        results=[DocumentOut.model_validate(document) for document in listing.results],
        groups=[DocumentGroupOut.model_validate(entry) for entry in listing.groups],
    )


# Muss vor „/documents/{document_id}“ stehen
@router.get("/documents/senders")
async def list_senders(catalog: Catalog) -> list[SenderOut]:
    """Alle Absender, zu denen es Dokumente gibt, alphabetisch."""
    return [SenderOut.model_validate(sender) for sender in senders_of(await catalog.find())]


@router.get("/documents/{document_id}")
async def get_document(
    document_id: int, paperless: Annotated[PaperlessClient, Depends(get_paperless)], catalog: Catalog
) -> DocumentOut:
    return DocumentOut.model_validate(await catalog.complete(await _load(paperless, document_id)))


@router.patch("/documents/{document_id}")
async def update_document(
    document_id: int,
    update: DocumentUpdate,
    settings: Annotated[Settings, Depends(get_app_settings)],
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    catalog: Catalog,
    session: Annotated[Session, Depends(get_session)],
) -> DocumentOut:
    """Ändert Titel und/oder Typ und schreibt die Änderung nach Paperless zurück."""
    changes: dict[str, Any] = {}
    if "title" in update.model_fields_set:
        if update.title is None:
            raise ValidationError("Der Titel darf nicht leer sein.")
        changes["title"] = update.title
    if "document_type" in update.model_fields_set:
        if update.document_type is None:
            changes["document_type"] = None
        elif update.document_type in DOCUMENT_TYPES:
            changes["document_type"] = await registry.id_for(update.document_type)
        else:
            raise ValidationError(f"Unbekannter Dokumenttyp: {update.document_type}")
    if not changes:
        raise ValidationError("Keine Änderung angegeben. Möglich sind „title“ und „document_type“.")

    upload = UploadRepository(session).find_by_paperless_id(document_id)
    known = upload is not None and bool(RecordRepository(session).fields(upload.id))
    try:
        # Ohne den Stand davor ließe sich die Änderung nicht zurücknehmen
        before = await paperless.get_document(document_id) if known else {}
        raw = await paperless.update_document(document_id, changes)
    except NotFoundError:
        raise NotFoundError(f"Dokument {document_id} gibt es nicht.") from None
    if upload is not None and known:
        _keep_in_record(session, upload.id, settings.upload_title_prefix, before, update)
    return DocumentOut.model_validate(await catalog.complete(raw))


def _keep_in_record(
    session: Session, upload_id: int, title_prefix: str, before: dict[str, Any], update: DocumentUpdate
) -> None:
    """Hält eine Änderung an der Detailseite auch in den eigenen Angaben fest, als Entscheidung des Menschen."""
    records, changes = RecordRepository(session), ChangeRepository(session)
    title = update.title.removeprefix(title_prefix) if update.title else None
    for key, name, value in (("titel", "title", title), ("typ", "document_type", update.document_type)):
        field = records.field(upload_id, key)
        if field is not None and name in update.model_fields_set:
            changes.remember_original(upload_id, key, before.get(name))
            records.change(field, value, by=ChangeSource.HUMAN, open_=False, mirrored=value is not None)
    session.commit()


@router.get("/documents/{document_id}/file")
async def get_document_file(
    document_id: int,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    download: Annotated[bool, Query(description="Original als Download statt Vorschau")] = False,
) -> StreamingResponse:
    """Vorschau (im Browser anzeigbar) oder mit ``download=true`` das Original."""
    if download:
        return await _proxy_file(paperless, document_id, "download", original=True)
    return await _proxy_file(paperless, document_id, "preview")


@router.get("/documents/{document_id}/thumb")
async def get_document_thumb(
    document_id: int, paperless: Annotated[PaperlessClient, Depends(get_paperless)]
) -> StreamingResponse:
    return await _proxy_file(paperless, document_id, "thumb", cache_seconds=300)


async def _load(paperless: PaperlessClient, document_id: int) -> dict[str, Any]:
    try:
        return await paperless.get_document(document_id)
    except NotFoundError:
        raise NotFoundError(f"Dokument {document_id} gibt es nicht.") from None


async def _proxy_file(
    paperless: PaperlessClient,
    document_id: int,
    kind: str,
    *,
    original: bool = False,
    cache_seconds: int = 0,
) -> StreamingResponse:
    """Reicht eine Datei aus Paperless stückweise an den Browser durch."""
    stack = AsyncExitStack()
    try:
        upstream = await stack.enter_async_context(paperless.stream_document_file(document_id, kind, original=original))
    except NotFoundError:
        raise NotFoundError(f"Dokument {document_id} gibt es nicht.") from None

    async def body() -> AsyncIterator[bytes]:
        try:
            async for chunk in upstream.aiter_bytes():
                yield chunk
        finally:
            # Verbindung zu Paperless erst schließen, wenn alles übertragen ist
            await stack.aclose()

    headers = {}
    if "content-disposition" in upstream.headers:
        headers["content-disposition"] = upstream.headers["content-disposition"]
    # Die Länge stimmt nur, wenn Paperless die Daten nicht komprimiert überträgt
    if "content-length" in upstream.headers and "content-encoding" not in upstream.headers:
        headers["content-length"] = upstream.headers["content-length"]
    headers["cache-control"] = f"private, max-age={cache_seconds}" if cache_seconds else "no-store"
    return StreamingResponse(
        body(),
        media_type=upstream.headers.get("content-type", "application/octet-stream"),
        headers=headers,
    )
