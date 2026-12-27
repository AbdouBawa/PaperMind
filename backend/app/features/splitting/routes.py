"""Stapel trennen und abgelegte Dokumente nachträglich teilen oder verbinden (F04)."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, Response

from app.db.models import UploadStatus
from app.features.splitting.schemas import DocumentsOut, MergeIn, SplitIn, StackOut
from app.features.splitting.service import StackService
from app.paperless.client import PaperlessClient
from app.web.deps import get_paperless

router = APIRouter(prefix="/stacks", tags=["Stapel"])

REPLACED_MARK = "[ersetzt] "


def get_stacks(request: Request) -> StackService:
    return cast(StackService, request.app.state.stacks)


Stacks = Annotated[StackService, Depends(get_stacks)]
Paperless = Annotated[PaperlessClient, Depends(get_paperless)]


@router.get("")
def list_stacks(stacks: Stacks) -> list[StackOut]:
    """Stapel, bei denen die KI nicht sicher ist, wo ein Dokument beginnt."""
    return [StackOut.model_validate(item) for item in stacks.waiting()]


@router.get("/{upload_id}")
async def get_stack(upload_id: int, stacks: Stacks, paperless: Paperless) -> StackOut:
    """Seiten einer Datei, auch eines schon abgelegten Dokuments."""
    await _ensure_file(upload_id, stacks, paperless)
    return StackOut.model_validate(await asyncio.to_thread(stacks.view, upload_id))


@router.get("/{upload_id}/pages/{page}")
def get_page(upload_id: int, page: int, stacks: Stacks) -> Response:
    headers = {"Cache-Control": "private, max-age=3600"}
    return Response(stacks.page_jpeg(upload_id, page), media_type="image/jpeg", headers=headers)


@router.post("/{upload_id}/split")
async def split_stack(upload_id: int, body: SplitIn, stacks: Stacks, paperless: Paperless) -> DocumentsOut:
    """Übernimmt die Trennung. Ein abgelegtes Dokument wird dabei ersetzt, in Paperless aber nicht gelöscht."""
    waiting = (await asyncio.to_thread(stacks.view, upload_id)).status == UploadStatus.TO_SPLIT
    async with _marked_as_replaced([] if waiting else [upload_id], stacks, paperless):
        return DocumentsOut(upload_ids=await asyncio.to_thread(stacks.split, upload_id, body.starts))


@router.post("/{upload_id}/merge")
async def merge_documents(upload_id: int, body: MergeIn, stacks: Stacks, paperless: Paperless) -> DocumentsOut:
    """Verbindet ein abgelegtes Dokument mit einem zweiten zu einem neuen."""
    both = [upload_id, body.with_upload_id]
    for item in both:
        await _ensure_file(item, stacks, paperless)
    async with _marked_as_replaced(both, stacks, paperless):
        return DocumentsOut(upload_ids=[await asyncio.to_thread(stacks.merge, *both)])


async def _ensure_file(upload_id: int, stacks: StackService, paperless: PaperlessClient) -> None:
    """Dokumente, deren Datei nicht im Eingang liegt, holt das Backend aus Paperless (nur lesen)."""
    if stacks.has_file(upload_id):
        return
    document_id = stacks.check_replaceable(upload_id)
    document = await paperless.get_document(document_id)
    async with paperless.stream_document_file(document_id, "download", original=True) as response:
        content = await response.aread()
    stacks.store(upload_id, document.get("original_file_name") or f"{document_id}.pdf", content)


async def _title(document_id: int, paperless: PaperlessClient) -> str:
    """Titel ohne die Marke, die ein abgebrochener früherer Versuch hinterlassen haben kann."""
    return str((await paperless.get_document(document_id))["title"]).removeprefix(REPLACED_MARK)


@asynccontextmanager
async def _marked_as_replaced(
    upload_ids: list[int], stacks: StackService, paperless: PaperlessClient
) -> AsyncIterator[None]:
    """Kennzeichnet die alten Dokumente in Paperless im Titel. Scheitert das Ersetzen, kommt der alte Titel zurück."""
    document_ids = [stacks.check_replaceable(upload_id) for upload_id in upload_ids]
    titles = {document_id: await _title(document_id, paperless) for document_id in document_ids}
    changed: list[int] = []
    try:
        for document_id, title in titles.items():
            await paperless.update_document(document_id, {"title": f"{REPLACED_MARK}{title}"[:128]})
            changed.append(document_id)
        yield
    except BaseException:
        for document_id in changed:
            await paperless.update_document(document_id, {"title": titles[document_id]})
        raise
