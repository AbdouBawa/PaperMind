"""Suche in den gelesenen Dokumenten (Meilenstein 2)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_search_service, get_upload_repository
from app.db.repositories import UploadRepository
from app.errors import ValidationError
from app.schemas.search import SearchHitOut, SearchOut
from app.services.search import SearchService

router = APIRouter(tags=["Suche"])


# Normales ``def``: FastAPI führt es in einem eigenen Thread aus, das Einbetten blockiert so nicht die Schleife.
@router.get("/search")
def search(
    q: Annotated[str, Query(max_length=500, description="Frage oder Stichwörter")],
    service: Annotated[SearchService, Depends(get_search_service)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    upload_id: Annotated[int | None, Query(ge=1, description="Nur in diesem Dokument (Upload) suchen")] = None,
) -> SearchOut:
    if not q.strip():
        raise ValidationError("Bitte eine Frage oder ein Stichwort eingeben.")
    hits = service.search(q, limit=limit, upload_id=upload_id)
    out = []
    for hit in hits:
        item = SearchHitOut.model_validate(hit)
        upload = uploads.get(hit.upload_id)
        if upload is not None:
            item.filename = upload.filename
            item.paperless_doc_id = upload.paperless_doc_id
        out.append(item)
    return SearchOut(query=q.strip(), hits=out)
