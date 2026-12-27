"""Suche in den gelesenen Dokumenten (Meilenstein 2)."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request

from app.db.repositories.uploads import UploadRepository
from app.errors import ValidationError
from app.features.search.schemas import SearchHitOut, SearchOut
from app.features.search.service import SearchService
from app.web.deps import get_upload_repository

router = APIRouter(tags=["Suche"])


def get_search_service(request: Request) -> SearchService:
    return cast(SearchService, request.app.state.search_service)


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
