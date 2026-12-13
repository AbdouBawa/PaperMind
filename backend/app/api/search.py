"""Suche in den gelesenen Dokumenten (Meilenstein 2)."""

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_search_service
from app.errors import ValidationError
from app.schemas.search import SearchHitOut, SearchOut
from app.services.search import SearchService

router = APIRouter(tags=["Suche"])


# Normales ``def``: FastAPI führt es in einem eigenen Thread aus, das Einbetten blockiert so nicht die Schleife.
@router.get("/search", response_model=SearchOut)
def search(
    q: str = Query(..., max_length=500, description="Frage oder Stichwörter"),
    limit: int = Query(5, ge=1, le=20),
    upload_id: int | None = Query(None, ge=1, description="Nur in diesem Dokument (Upload) suchen"),
    service: SearchService = Depends(get_search_service),
) -> SearchOut:
    if not q.strip():
        raise ValidationError("Bitte eine Frage oder ein Stichwort eingeben.")
    hits = service.search(q, limit=limit, upload_id=upload_id)
    return SearchOut(query=q.strip(), hits=[SearchHitOut.model_validate(hit) for hit in hits])
