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
from app.db.repositories.persons import PersonRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.document_types import DOCUMENT_TYPES
from app.errors import NotFoundError, ValidationError
from app.features.documents.lookups import CorrespondentLookup
from app.features.documents.schemas import DocumentOut, DocumentPage, DocumentSort, DocumentUpdate
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.deps import get_app_settings, get_paperless, get_session, get_type_registry

router = APIRouter(tags=["Dokumente"])


def get_correspondent_lookup(request: Request) -> CorrespondentLookup:
    return cast(CorrespondentLookup, request.app.state.correspondent_lookup)


# Nur diese Felder werden für die Liste aus Paperless geholt (kein Volltext)
LIST_FIELDS = "id,title,document_type,correspondent,created,added,mime_type,page_count,original_file_name"


def _own_data(session: Session, documents: list[DocumentOut]) -> list[DocumentOut]:
    """Ergänzt, was nur PaperMind weiß: den Eintrag im Eingang und die Person."""
    uploads = UploadRepository(session).by_paperless_ids([document.id for document in documents])
    persons = PersonRepository(session)
    links = persons.links([upload.id for upload in uploads.values()])
    names = {person.id: person.name for person in persons.list_all()}
    for document in documents:
        upload = uploads.get(document.id)
        if upload is not None:
            document.upload_id = upload.id
            link = links.get(upload.id)
            document.person = names.get(link.person_id or 0) if link else None
    return documents


async def _to_out(raw: dict[str, Any], registry: DocumentTypeRegistry, correspondents: dict[int, str]) -> DocumentOut:
    return DocumentOut(
        id=raw["id"],
        title=raw.get("title") or "(ohne Titel)",
        document_type=await registry.name_for(raw.get("document_type")),
        document_type_id=raw.get("document_type"),
        correspondent=correspondents.get(raw.get("correspondent") or 0),
        created=raw.get("created"),
        added=raw.get("added"),
        mime_type=raw.get("mime_type"),
        page_count=raw.get("page_count"),
        original_file_name=raw.get("original_file_name"),
    )


@router.get("/documents")
async def list_documents(
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    lookup: Annotated[CorrespondentLookup, Depends(get_correspondent_lookup)],
    session: Annotated[Session, Depends(get_session)],
    q: Annotated[str | None, Query(description="Suche in Titel und Inhalt")] = None,
    type_name: Annotated[str | None, Query(alias="type", description="Name eines Dokumenttyps")] = None,
    date_from: Annotated[date | None, Query(description="Dokumentdatum ab (einschließlich)")] = None,
    date_to: Annotated[date | None, Query(description="Dokumentdatum bis (einschließlich)")] = None,
    sort: Annotated[DocumentSort, Query()] = DocumentSort.CREATED_DESC,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DocumentPage:
    params: dict[str, Any] = {
        "page": page,
        "page_size": page_size,
        "ordering": sort.value,
        "fields": LIST_FIELDS,
    }
    if q and q.strip():
        params["title_content"] = q.strip()
    if type_name:
        params["document_type__id"] = await registry.id_for(type_name)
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
        results=_own_data(session, [await _to_out(row, registry, names) for row in rows]),
    )


@router.get("/documents/{document_id}")
async def get_document(
    document_id: int,
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    lookup: Annotated[CorrespondentLookup, Depends(get_correspondent_lookup)],
    session: Annotated[Session, Depends(get_session)],
) -> DocumentOut:
    raw = await _load(paperless, document_id)
    names = await lookup.names_for({raw["correspondent"]} if raw.get("correspondent") else set())
    return _own_data(session, [await _to_out(raw, registry, names)])[0]


@router.patch("/documents/{document_id}")
async def update_document(
    document_id: int,
    update: DocumentUpdate,
    settings: Annotated[Settings, Depends(get_app_settings)],
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
    lookup: Annotated[CorrespondentLookup, Depends(get_correspondent_lookup)],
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
    names = await lookup.names_for({raw["correspondent"]} if raw.get("correspondent") else set())
    return _own_data(session, [await _to_out(raw, registry, names)])[0]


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
