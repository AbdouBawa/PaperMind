"""KI-Extraktion (Meilenstein 2): Dokumenttyp und Felder eines gelesenen Uploads.

Nur lesend gegenüber Paperless: Das Ergebnis liegt in der eigenen Tabelle ``extraktion``, bis der Nutzer es prüft.
"""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.db.models import UploadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.persons import PersonRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError, ValidationError
from app.features.extraction.schemas import ExtractionOut, ReviewItemOut, extraction_out, review_item
from app.features.extraction.service import ExtractionService
from app.features.persons.schemas import DocumentPersonOut
from app.features.persons.service import PersonService
from app.web.deps import get_extraction_repository, get_session, get_upload_repository

router = APIRouter(tags=["Extraktion"])


def get_extraction_service(request: Request) -> ExtractionService:
    return cast(ExtractionService, request.app.state.extraction_service)


@router.get("/uploads/{upload_id}/extraction")
def get_extraction(
    upload_id: int,
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
) -> ExtractionOut:
    upload = uploads.get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} nicht gefunden.")
    row = extractions.get(upload_id)
    if row is None:
        raise NotFoundError("Für diesen Upload gibt es noch keine KI-Auswertung.")
    return extraction_out(upload, row)


# Normales ``def``: Der Aufruf des Sprachmodells blockiert (etwa 5 bis 30 s), FastAPI nutzt dafür einen eigenen Thread.
@router.post("/uploads/{upload_id}/extract")
def run_extraction(
    upload_id: int,
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    service: Annotated[ExtractionService, Depends(get_extraction_service)],
) -> ExtractionOut:
    """Wertet einen schon gelesenen Upload (neu) aus, z. B. ältere Uploads oder nach einem Modellwechsel."""
    upload = uploads.get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} nicht gefunden.")
    if upload.status == UploadStatus.FAILED.value:
        raise ValidationError("Paperless hat den Import abgelehnt, darum wird nicht ausgewertet.")
    row = service.run(upload_id, raise_errors=True)
    if row is None:
        raise ValidationError(
            "Paperless hat den Import während der Auswertung abgelehnt, das Ergebnis wurde verworfen."
        )
    return extraction_out(upload, row)


@router.get("/review")
def list_review(
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    extractions: Annotated[ExtractionRepository, Depends(get_extraction_repository)],
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[ReviewItemOut]:
    """Fertig ausgewertete Uploads für die Prüfansicht, neueste zuerst. Entscheidungen werden noch nicht gespeichert."""
    items = []
    service = PersonService(session)
    persons = PersonRepository(session)
    for row in extractions.list_done(limit):
        upload = uploads.get(row.upload_id)
        # Von Paperless abgelehnte Importe gehören nicht in die Prüfliste
        if upload is not None and upload.status != UploadStatus.FAILED.value:
            link = persons.link(upload.id)
            person = DocumentPersonOut.model_validate(service.describe(link)) if link else None
            items.append(review_item(upload, row, person))
    return items
