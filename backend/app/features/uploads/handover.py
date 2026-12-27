"""Übergibt Dateien aus dem Eingang an Paperless, im Hintergrund und mit Wiederholung (F01).

Alles mit Status ``hochgeladen`` wartet auf die Übergabe. Ist Paperless aus, bleibt es dabei und wird später nachgeholt,
auch nach einem Neustart. Der Lauf verfolgt außerdem laufende Importe, damit niemand die Seite offen haben muss.
"""

import asyncio
import json
import logging
import time
from datetime import timedelta
from pathlib import Path, PurePath

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Upload, UploadStatus, utc_now
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError, PaperlessError, PaperlessUnreachableError
from app.features.reading.inbox import Inbox
from app.features.reading.reading_queue import IMPORT_FAILED_TEXT
from app.features.uploads.file_validation import ALLOWED_EXTENSIONS
from app.features.uploads.status import refresh_uploads
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry

logger = logging.getLogger(__name__)

POLL_SECONDS = 2.0
UNREACHABLE_PAUSE = 15.0
FOLLOW_SECONDS = 10.0
FILE_MISSING_TEXT = "Die Datei liegt nicht mehr im Eingang. Bitte neu hochladen."
DELETED_TEXT = "Das Dokument wurde in Paperless gelöscht."


class PaperlessHandover:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        paperless: PaperlessClient,
        types: DocumentTypeRegistry,
        inbox: Inbox,
        title_prefix: str = "",
    ) -> None:
        self._session_factory = session_factory
        self._paperless = paperless
        self._types = types
        self._inbox = inbox
        self._title_prefix = title_prefix
        # Upload-Seite und Hintergrundlauf dürfen dieselbe Datei nicht zugleich übergeben
        self._active: set[int] = set()

    async def run(self) -> None:
        """Läuft, bis die Aufgabe beim Beenden abgebrochen wird."""
        follow_at = 0.0
        while True:
            pause = POLL_SECONDS
            try:
                await self.flush()
                if time.monotonic() >= follow_at:
                    await self.follow_imports()
                    follow_at = time.monotonic() + FOLLOW_SECONDS
            except PaperlessUnreachableError:
                pause = UNREACHABLE_PAUSE
            except Exception:
                logger.exception("Übergabe an Paperless gescheitert")
                pause = UNREACHABLE_PAUSE
            await asyncio.sleep(pause)

    async def flush(self) -> None:
        """Ein Durchgang über alles Wartende. Wirft nur, wenn Paperless nicht erreichbar ist."""
        with self._session_factory() as session:
            waiting = [upload.id for upload in UploadRepository(session).with_status(UploadStatus.UPLOADED)]
        for upload_id in waiting:
            try:
                await self.hand_over(upload_id)
            except PaperlessUnreachableError:
                raise
            except PaperlessError as error:
                logger.warning("Paperless nimmt Upload %s nicht an: %s", upload_id, error.detail)

    async def follow_imports(self) -> None:
        with self._session_factory() as session:
            uploads = UploadRepository(session)
            await refresh_uploads(uploads.with_status(UploadStatus.PROCESSING), self._paperless, uploads)

    async def hand_over(self, upload_id: int) -> None:
        """Übergibt einen wartenden Upload.

        Ist Paperless nicht erreichbar, wartet er weiter. Jede andere Ablehnung setzt ihn auf ``fehler``.
        """
        if upload_id in self._active:
            return
        self._active.add(upload_id)
        try:
            with self._session_factory() as session:
                upload = UploadRepository(session).get(upload_id)
                if upload is not None and upload.status == UploadStatus.UPLOADED.value:
                    await self._hand_over(upload, UploadRepository(session))
        finally:
            self._active.discard(upload_id)

    async def _hand_over(self, upload: Upload, uploads: UploadRepository) -> None:
        file = self._inbox.file(upload.id)
        if file is None:
            self._fail(upload, uploads, FILE_MISSING_TEXT)
            return
        try:
            # Riss der letzte Versuch mitten in der Übergabe ab, kann Paperless die Datei trotzdem schon haben
            task_id = await self._earlier_task(upload, uploads) or await self._post(upload, uploads, file)
        except PaperlessUnreachableError as error:
            upload.error_text = error.detail
            uploads.save(upload)
            raise
        except PaperlessError as error:
            self._fail(upload, uploads, error.detail)
            raise
        upload.paperless_task_id = task_id
        upload.status = UploadStatus.PROCESSING.value
        upload.error_text = None
        uploads.save(upload)

    async def _post(self, upload: Upload, uploads: UploadRepository, file: Path) -> str:
        type_id = await self._types.id_for(upload.chosen_type) if upload.chosen_type else None
        upload.handover_since = upload.handover_since or utc_now()
        uploads.save(upload)
        title = upload.chosen_title or PurePath(upload.filename).stem
        return await self._paperless.post_document(
            filename=upload.filename,
            content=await asyncio.to_thread(file.read_bytes),
            mime_type=ALLOWED_EXTENSIONS[PurePath(upload.filename).suffix.lower()],
            # Paperless erlaubt höchstens 128 Zeichen im Titel
            title=f"{self._title_prefix}{title}"[:128],
            document_type_id=type_id,
        )

    async def _earlier_task(self, upload: Upload, uploads: UploadRepository) -> str | None:
        if upload.handover_since is None:
            return None
        for task in await self._paperless.import_tasks_since(upload.handover_since - timedelta(seconds=5)):
            named = upload.filename in json.dumps(task.get("input_data"), ensure_ascii=False)
            if named and not uploads.knows_task(task["task_id"]):
                return str(task["task_id"])
        return None

    @staticmethod
    def _fail(upload: Upload, uploads: UploadRepository, reason: str) -> None:
        upload.status = UploadStatus.FAILED.value
        upload.error_text = reason
        uploads.save(upload)
        # Das Lesen läuft unabhängig davon und kann schon fertig sein
        uploads.discard_derived(upload.id, IMPORT_FAILED_TEXT)

    async def forget_deleted(self, upload_id: int) -> bool:
        """Gibt es das Dokument in Paperless nicht mehr, gilt der Upload nicht länger: Die Datei darf neu kommen."""
        with self._session_factory() as session:
            uploads = UploadRepository(session)
            upload = uploads.get(upload_id)
            if upload is None or upload.paperless_doc_id is None:
                return False
            try:
                await self._paperless.get_document(upload.paperless_doc_id)
            except NotFoundError:
                self._fail(upload, uploads, DELETED_TEXT)
                return True
            except PaperlessError:
                return False
            return False
