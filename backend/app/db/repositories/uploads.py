"""Datenzugriff für Uploads."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import DocumentPerson, Extraction, ReadState, ReadStatus, Upload, UploadStatus
from app.db.repositories.chunks import ChunkRepository
from app.db.repositories.events import EventRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.tasks import TaskRepository

# Abgelehnt oder durch neue Dokumente ersetzt (F04): Die eigenen Angaben dazu gelten nicht mehr
NOT_VALID = (UploadStatus.FAILED.value, UploadStatus.REPLACED.value)


class UploadRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, filename: str, chosen_type: str | None, chosen_title: str | None = None) -> Upload:
        upload = Upload(filename=filename, chosen_type=chosen_type, chosen_title=chosen_title)
        self._session.add(upload)
        self._session.commit()
        return upload

    def add(
        self,
        *,
        filename: str,
        checksum: str,
        chosen_type: str | None = None,
        chosen_title: str | None = None,
        scan_file: str | None = None,
    ) -> Upload:
        """Wie ``create``, aber ohne Festschreiben: Erst muss die Datei im Eingang liegen."""
        upload = Upload(
            filename=filename,
            checksum=checksum,
            chosen_type=chosen_type,
            chosen_title=chosen_title,
            scan_file=scan_file,
        )
        self._session.add(upload)
        self._session.flush()
        return upload

    def find_by_checksum(self, checksum: str) -> Upload | None:
        """Neuester Upload mit demselben Inhalt. Gescheiterte zählen nicht, die darf man neu schicken."""
        return self._session.scalar(
            select(Upload)
            .where(Upload.checksum == checksum, Upload.status != UploadStatus.FAILED.value)
            .order_by(Upload.id.desc())
            .limit(1)
        )

    def earlier_place(self, upload: Upload) -> str | None:
        """Ablageort, den dieselbe Datei bei einem früheren, gescheiterten Versuch bekam."""
        return self._session.scalar(
            select(Upload.place)
            .where(Upload.checksum == upload.checksum, Upload.id != upload.id, Upload.place.is_not(None))
            .order_by(Upload.id.desc())
            .limit(1)
        )

    def with_status(self, status: UploadStatus) -> list[Upload]:
        return list(self._session.scalars(select(Upload).where(Upload.status == status.value).order_by(Upload.id)))

    def parts_of(self, stack_id: int) -> list[Upload]:
        """Dokumente, in die ein Stapel geteilt wurde."""
        return list(self._session.scalars(select(Upload).where(Upload.stack_id == stack_id)))

    def still_in_scan_folder(self) -> list[Upload]:
        """Angenommen, aber die Datei ist noch nicht verschoben (z. B. weil das Backend dazwischen endete)."""
        return list(self._session.scalars(select(Upload).where(Upload.scan_file.is_not(None))))

    def knows_task(self, task_id: str) -> bool:
        return self._session.scalar(select(Upload.id).where(Upload.paperless_task_id == task_id).limit(1)) is not None

    def get(self, upload_id: int) -> Upload | None:
        return self._session.get(Upload, upload_id)

    def find_by_paperless_id(self, document_id: int) -> Upload | None:
        """Neuester Upload zu einem Paperless-Dokument, Abgelehntes und Ersetztes ausgenommen."""
        return self._session.scalar(
            select(Upload)
            .where(Upload.paperless_doc_id == document_id, Upload.status.not_in(NOT_VALID))
            .order_by(Upload.id.desc())
            .limit(1)
        )

    def is_replaced(self, document_id: int) -> bool:
        query = select(Upload.id).where(Upload.paperless_doc_id == document_id)
        return self._session.scalar(query.where(Upload.status == UploadStatus.REPLACED.value).limit(1)) is not None

    def by_paperless_ids(self, document_ids: list[int] | None) -> dict[int, Upload]:
        """Wie ``find_by_paperless_id`` für mehrere Dokumente (``None``: alle), der neueste Upload zählt."""
        query = select(Upload).where(Upload.paperless_doc_id.is_not(None), Upload.status.not_in(NOT_VALID))
        if document_ids is not None:
            query = query.where(Upload.paperless_doc_id.in_(document_ids))
        rows = self._session.scalars(query.order_by(Upload.id))
        return {row.paperless_doc_id: row for row in rows if row.paperless_doc_id is not None}

    def create_from_paperless(self, *, filename: str, chosen_type: str | None, paperless_doc_id: int) -> Upload:
        """Eintrag für ein Dokument, das schon in Paperless liegt (nicht über PaperMind hochgeladen)."""
        upload = Upload(
            filename=filename,
            chosen_type=chosen_type,
            paperless_doc_id=paperless_doc_id,
            status=UploadStatus.DONE.value,
        )
        self._session.add(upload)
        self._session.commit()
        return upload

    def list_recent(self, limit: int) -> list[Upload]:
        query = select(Upload).order_by(Upload.created_at.desc(), Upload.id.desc()).limit(limit)
        return list(self._session.scalars(query))

    def save(self, upload: Upload) -> Upload:
        self._session.add(upload)
        self._session.commit()
        if upload.paperless_doc_id is not None:
            TaskRepository(self._session).link_document(upload.id)
            EventRepository(self._session).link_document(upload.id)
        return upload

    def discard_derived(self, upload_id: int, reason: str) -> None:
        """Entfernt, was aus der Datei entstanden ist (Abschnitte, Auswertung), z. B. wenn Paperless den Import ablehnt.

        Sonst stünde ein Dokument in Suche, Chat und Prüfen, das es in Paperless nicht gibt. Der Lesestand bleibt mit
        Begründung stehen, damit die Oberfläche zeigt, warum.
        """
        ChunkRepository(self._session).delete_for_upload(upload_id)
        RecordRepository(self._session).forget_upload(upload_id)
        TaskRepository(self._session).forget_upload(upload_id)
        EventRepository(self._session).forget_upload(upload_id)
        extraction = self._session.get(Extraction, upload_id)
        if extraction is not None:
            self._session.delete(extraction)
        person = self._session.get(DocumentPerson, upload_id)
        if person is not None:
            self._session.delete(person)
        state = self._session.get(ReadState, upload_id)
        if state is not None:
            state.status = ReadStatus.FAILED.value
            state.error_text = reason
        self._session.commit()

    def count_since(self, since: datetime) -> int:
        query = select(func.count()).select_from(Upload).where(Upload.created_at >= since)
        return self._session.scalar(query) or 0

    def count_open(self) -> int:
        query = select(func.count()).select_from(Upload).where(Upload.status == UploadStatus.PROCESSING.value)
        return self._session.scalar(query) or 0
