"""Abgleich des Importstatus mit Paperless.

Nach dem Upload arbeitet Paperless die Datei im Hintergrund ab. Der Stand
steht unter ``/api/tasks/?task_id=...`` und wird hier in den eigenen Status übersetzt.
"""

import asyncio
import logging
from typing import Any

from app.db.models import Upload, UploadStatus
from app.db.repositories import UploadRepository
from app.errors import PaperlessError
from app.services.paperless import PaperlessClient
from app.services.reading_queue import IMPORT_FAILED_TEXT

logger = logging.getLogger(__name__)

_FAILED_STATES = {"failure", "revoked"}


async def refresh_upload(
    upload: Upload, paperless: PaperlessClient, uploads: UploadRepository
) -> Upload:
    """Holt für einen laufenden Import den aktuellen Stand. Fertige Uploads bleiben unverändert.

    Ist Paperless gerade nicht erreichbar, bleibt der gespeicherte Stand stehen.
    Die Abfrage wird beim nächsten Aufruf einfach wiederholt.
    """
    await refresh_uploads([upload], paperless, uploads)
    return upload


async def refresh_uploads(
    items: list[Upload], paperless: PaperlessClient, uploads: UploadRepository
) -> list[Upload]:
    """Gleicht mehrere Uploads ab. Die Abfragen an Paperless laufen gleichzeitig."""
    open_items = [
        item
        for item in items
        if item.status == UploadStatus.PROCESSING.value and item.paperless_task_id
    ]
    tasks = await asyncio.gather(*(_fetch_task(item, paperless) for item in open_items))
    for item, task in zip(open_items, tasks):
        if task is not None and _apply(item, task):
            uploads.save(item)
            if item.status == UploadStatus.FAILED.value:
                # Das Lesen läuft unabhängig von Paperless und kann schon fertig sein
                uploads.discard_derived(item.id, IMPORT_FAILED_TEXT)
    return items


async def _fetch_task(upload: Upload, paperless: PaperlessClient) -> dict[str, Any] | None:
    try:
        # ``None`` heißt: Paperless kennt die Aufgabe noch nicht (kurz nach dem Upload normal)
        return await paperless.get_task(upload.paperless_task_id or "")
    except PaperlessError as error:
        logger.warning("Status für Upload %s nicht abrufbar: %s", upload.id, error.detail)
        return None


def _apply(upload: Upload, task: dict[str, Any]) -> bool:
    """Überträgt den Stand der Paperless-Aufgabe. ``True``, wenn sich etwas geändert hat."""
    state = str(task.get("status", "")).lower()
    if state == "success":
        upload.status = UploadStatus.DONE.value
        upload.paperless_doc_id = _document_id(task)
        upload.error_text = None
        return True
    if state in _FAILED_STATES:
        upload.status = UploadStatus.FAILED.value
        upload.error_text = describe_failure(task)
        return True
    # pending/started: Paperless arbeitet noch
    return False


def _document_id(task: dict[str, Any]) -> int | None:
    """Liest die ID des entstandenen Dokuments aus der Aufgabe."""
    related = task.get("related_document_ids") or []
    if related:
        return int(related[0])
    result = task.get("result_data")
    if isinstance(result, dict) and result.get("document_id") is not None:
        return int(result["document_id"])
    # Ältere Paperless-Versionen
    if task.get("related_document") is not None:
        return int(task["related_document"])
    return None


def describe_failure(task: dict[str, Any]) -> str:
    """Baut aus der Antwort von Paperless eine anzeigbare Fehlermeldung."""
    if str(task.get("status", "")).lower() == "revoked":
        return "Der Import wurde in Paperless abgebrochen."
    result = task.get("result_data")
    text = ""
    if isinstance(result, dict):
        for key in ("error_message", "error", "reason", "message", "detail"):
            if result.get(key):
                text = str(result[key])
                break
        else:
            text = ", ".join(f"{key}: {value}" for key, value in result.items())
    elif result:
        text = str(result)
    elif task.get("result"):
        # Ältere Paperless-Versionen
        text = str(task["result"])
    text = text.strip().rstrip(":").strip()
    if "duplicate" in text.lower():
        return f"Paperless hat die Datei als Duplikat abgelehnt. ({text[:300]})"
    if not text:
        return "Paperless konnte die Datei nicht verarbeiten (ohne weitere Angabe)."
    return f"Paperless konnte die Datei nicht verarbeiten: {text[:400]}"
