"""Annahme einer geprüften Datei, gleich ob von der Upload-Seite oder aus dem Scan-Ordner (F01).

Erst liegt die Datei sicher im Eingang, dann geht es weiter: Die Übergabe an Paperless (``handover.py``) und das Lesen
sind eigene Schritte, die sich nach einem Ausfall oder Neustart wiederholen.
"""

import hashlib
import threading
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ExtractionStatus, ReadState, ReadStatus, Upload, UploadStatus
from app.db.repositories.boxes import BoxRepository
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError, ValidationError
from app.features.reading.reading_queue import ReadingQueue
from app.features.splitting.pages import page_count
from app.features.uploads.file_validation import ValidatedFile
from app.inbox import Inbox


@dataclass(frozen=True)
class Accepted:
    """``duplicate``: Dieselbe Datei gab es schon, ``upload_id`` ist dann der frühere Upload."""

    upload_id: int
    duplicate: bool


class Intake:
    def __init__(self, session_factory: sessionmaker[Session], inbox: Inbox, reading: ReadingQueue | None) -> None:
        self._session_factory = session_factory
        self._inbox = inbox
        self._reading = reading
        # Upload-Seite und Scan-Ordner laufen in verschiedenen Threads und könnten dieselbe Datei zugleich bringen
        self._lock = threading.Lock()

    def accept(
        self,
        file: ValidatedFile,
        *,
        chosen_type: str | None = None,
        chosen_title: str | None = None,
        scan_file: str | None = None,
        duplex: bool = False,
    ) -> Accepted:
        checksum = hashlib.sha256(file.content).hexdigest()
        with self._lock, self._session_factory() as session:
            uploads = UploadRepository(session)
            known = uploads.find_by_checksum(checksum)
            if known is not None:
                return Accepted(known.id, duplicate=True)
            upload = uploads.add(
                filename=file.filename,
                checksum=checksum,
                chosen_type=chosen_type,
                chosen_title=chosen_title,
                scan_file=scan_file,
            )
            pages = page_count(file.content, file.filename)
            # Dasselbe Papier noch einmal, nachdem der erste Versuch gescheitert ist: Es liegt schon in der Kiste
            upload.place = uploads.earlier_place(upload) or BoxRepository(session).take_sheets(pages, duplex=duplex)
            if self._reading is not None and pages > 1:
                # Erst muss feststehen, wie viele Dokumente darin sind (F04)
                upload.status = UploadStatus.SORTING.value
            # Festgeschrieben wird zuletzt: Gibt es den Eintrag, dann liegt auch die Datei im Eingang
            self._inbox.store(upload.id, file.filename, file.content)
            if self._reading is not None:
                session.add(ReadState(upload_id=upload.id, status=ReadStatus.WAITING.value))
            session.commit()
        if self._reading is not None:
            self._reading.enqueue(upload.id)
        return Accepted(upload.id, duplicate=False)

    def retry(self, upload_id: int) -> None:
        """Wiederholt den Schritt, an dem ein Upload gescheitert ist. Läuft oder stimmt alles, passiert nichts."""
        with self._session_factory() as session:
            upload = UploadRepository(session).get(upload_id)
            if upload is None:
                raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
            if upload.status in (UploadStatus.TO_SPLIT.value, UploadStatus.SPLIT.value, UploadStatus.REPLACED.value):
                raise ValidationError("Diese Datei wird nicht mehr selbst verarbeitet, nur ihre einzelnen Dokumente.")
            state = ReadStateRepository(session).get(upload_id)
            extraction = ExtractionRepository(session).get(upload_id)
            read_again = state is not None and state.status == ReadStatus.FAILED.value
            if upload.status == UploadStatus.FAILED.value:
                self._reopen(session, upload)
                read_again = True
            extract_again = extraction is not None and extraction.status == ExtractionStatus.FAILED.value
        if self._reading is None:
            return
        if read_again:
            self._reading.enqueue(upload_id)
        elif extract_again:
            self._reading.enqueue_extraction(upload_id)

    def _reopen(self, session: Session, upload: Upload) -> None:
        uploads = UploadRepository(session)
        if self._inbox.file(upload.id) is None:
            raise ValidationError("Die Datei liegt nicht mehr im Eingang. Bitte neu hochladen.")
        if upload.checksum and uploads.find_by_checksum(upload.checksum) is not None:
            raise ValidationError("Diese Datei ist inzwischen schon vorhanden.")
        upload.status = UploadStatus.UPLOADED.value
        upload.error_text = upload.paperless_task_id = upload.paperless_doc_id = upload.handover_since = None
        uploads.save(upload)
