"""Dokumente aus Paperless: Liste, Detail, Datei und Änderungen.

Alle Zugriffe laufen über das Backend. Der Browser sieht weder die Adresse von
Paperless noch den Token, auch nicht bei Vorschau und Download.
"""

from contextlib import AsyncExitStack
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.api.deps import get_correspondent_lookup, get_paperless, get_type_registry
from app.document_types import DOCUMENT_TYPES
from app.errors import NotFoundError, ValidationError
from app.schemas.document import DocumentOut, DocumentPage, DocumentSort, DocumentUpdate
from app.services.lookups import CorrespondentLookup
from app.services.paperless import PaperlessClient
from app.services.type_registry import DocumentTypeRegistry

router = APIRouter(tags=["Dokumente"])

# Nur diese Felder werden für die Liste aus Paperless geholt (kein Volltext)
LIST_FIELDS = "id,title,document_type,correspondent,created,added,mime_type,page_count,original_file_name"


async def _to_out(
    raw: dict[str, Any], registry: DocumentTypeRegistry, correspondents: dict[int, str]
) -> DocumentOut:
    return DocumentOut(
        id=raw["id"],
        title=raw.get("title") or "(ohne Titel)",
        document_type=await registry.name_for(raw.get("document_type")),
        document_type_id=raw.get("document_type"),
        correspondent=correspondents.get(raw.get("correspondent")),
        created=raw.get("created"),
        added=raw.get("added"),
        mime_type=raw.get("mime_type"),
        page_count=raw.get("page_count"),
        original_file_name=raw.get("original_file_name"),
    )


@router.get("/documents", response_model=DocumentPage)
async def list_documents(
    q: str | None = Query(None, description="Suche in Titel und Inhalt"),
    type: str | None = Query(None, description="Name eines Dokumenttyps"),
    date_from: date | None = Query(None, description="Dokumentdatum ab (einschließlich)"),
    date_to: date | None = Query(None, description="Dokumentdatum bis (einschließlich)"),
    sort: DocumentSort = Query(DocumentSort.CREATED_DESC),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    paperless: PaperlessClient = Depends(get_paperless),
    registry: DocumentTypeRegistry = Depends(get_type_registry),
    lookup: CorrespondentLookup = Depends(get_correspondent_lookup),
) -> DocumentPage:
    params: dict[str, Any] = {
        "page": page,
        "page_size": page_size,
        "ordering": sort.value,
        "fields": LIST_FIELDS,
    }
    if q and q.strip():
        params["title_content"] = q.strip()
    if type:
        params["document_type__id"] = await registry.id_for(type)
    if date_from:
        params["created__date__gte"] = date_from.isoformat()
    if date_to:
        params["created__date__lte"] = date_to.isoformat()
    if date_from and date_to and date_from > date_to:
        raise ValidationError("Der Zeitraum ist ungültig: „von“ liegt nach „bis“.")

    try:
        data = await paperless.list_documents(params)
    except NotFoundError:
        # Paperless meldet 404 für Seiten hinter dem Ende. Für die Oberfläche ist das eine leere Seite.
        first_page = await paperless.list_documents({**params, "page": 1, "page_size": 1})
        return DocumentPage(count=first_page.get("count", 0), page=page, page_size=page_size, results=[])

    rows = data.get("results", [])
    correspondent_ids = {row["correspondent"] for row in rows if row.get("correspondent")}
    names = await lookup.names_for(correspondent_ids)
    return DocumentPage(
        count=data.get("count", 0),
        page=page,
        page_size=page_size,
        results=[await _to_out(row, registry, names) for row in rows],
    )


@router.get("/documents/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: int,
    paperless: PaperlessClient = Depends(get_paperless),
    registry: DocumentTypeRegistry = Depends(get_type_registry),
    lookup: CorrespondentLookup = Depends(get_correspondent_lookup),
) -> DocumentOut:
    raw = await _load(paperless, document_id)
    names = await lookup.names_for({raw["correspondent"]} if raw.get("correspondent") else set())
    return await _to_out(raw, registry, names)


@router.patch("/documents/{document_id}", response_model=DocumentOut)
async def update_document(
    document_id: int,
    update: DocumentUpdate,
    paperless: PaperlessClient = Depends(get_paperless),
    registry: DocumentTypeRegistry = Depends(get_type_registry),
    lookup: CorrespondentLookup = Depends(get_correspondent_lookup),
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

    try:
        raw = await paperless.update_document(document_id, changes)
    except NotFoundError:
        raise NotFoundError(f"Dokument {document_id} gibt es nicht.") from None
    names = await lookup.names_for({raw["correspondent"]} if raw.get("correspondent") else set())
    return await _to_out(raw, registry, names)


@router.get("/documents/{document_id}/file")
async def get_document_file(
    document_id: int,
    download: bool = Query(False, description="Original als Download statt Vorschau"),
    paperless: PaperlessClient = Depends(get_paperless),
) -> StreamingResponse:
    """Vorschau (im Browser anzeigbar) oder mit ``download=true`` das Original."""
    if download:
        return await _proxy_file(paperless, document_id, "download", original=True)
    return await _proxy_file(paperless, document_id, "preview")


@router.get("/documents/{document_id}/thumb")
async def get_document_thumb(
    document_id: int, paperless: PaperlessClient = Depends(get_paperless)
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
        upstream = await stack.enter_async_context(
            paperless.stream_document_file(document_id, kind, original=original)
        )
    except NotFoundError:
        raise NotFoundError(f"Dokument {document_id} gibt es nicht.") from None

    async def body():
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
