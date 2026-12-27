"""Kennzahlen für das Dashboard, berechnet aus echten Daten."""

import logging
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends

from app.db.models import utc_now
from app.db.repositories.tasks import TaskRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import PaperlessError
from app.features.stats.schemas import StatsOut
from app.paperless.client import PaperlessClient
from app.web.deps import get_paperless, get_task_repository, get_upload_repository

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Kennzahlen"])

# „Diese Woche“ heißt hier: heute und die sechs folgenden Tage
WEEK_DAYS = 7


@router.get("/stats")
async def get_stats(
    paperless: Annotated[PaperlessClient, Depends(get_paperless)],
    uploads: Annotated[UploadRepository, Depends(get_upload_repository)],
    tasks: Annotated[TaskRepository, Depends(get_task_repository)],
) -> StatsOut:
    today = date.today()
    try:
        documents_total: int | None = await paperless.count_documents()
    except PaperlessError as error:
        # Die eigenen Zahlen sind auch ohne Paperless sinnvoll
        logger.warning("Dokumentanzahl nicht abrufbar: %s", error.detail)
        documents_total = None
    return StatsOut(
        documents_total=documents_total,
        uploads_last_7_days=uploads.count_since(utc_now() - timedelta(days=7)),
        tasks_open=tasks.count_open(),
        tasks_overdue=tasks.count_open_due_before(today),
        tasks_due_this_week=tasks.count_open_due_between(today, today + timedelta(days=WEEK_DAYS - 1)),
        tasks_done=tasks.count_done(),
    )
