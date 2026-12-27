"""Auswertung eines Uploads: Text holen, auswerten, Ergebnis speichern."""

from __future__ import annotations

import copy
import json
import threading
import time
from dataclasses import asdict
from datetime import date
from typing import Any

from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.attributes import flag_modified

from app.db.models import Extraction, ExtractionStatus, UploadStatus
from app.db.repositories.chunks import ChunkRepository
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import AppError
from app.features.calendar.appointments import AppointmentEvents, FoundAppointment
from app.features.extraction.fields import FIELD_KINDS
from app.features.extraction.model import ExtractionOfflineError, JsonModel
from app.features.extraction.result import DEFAULT_MAX_CHARS, ExtractedAppointment, ExtractionResult, extract
from app.features.extraction.text import pages_from_chunks
from app.features.records.service import SAFE_CONFIDENCE, Finding, RecordService
from app.features.tasks.deadlines import DeadlineTasks, FoundDeadline

IMPORT_REJECTED_TEXT = "Paperless hat den Import abgelehnt."


class ExtractionNotReadyError(AppError):
    """Der Upload wurde noch nicht gelesen, es gibt keinen Text."""

    status_code = 409
    code = "not_read"


def findings(fields: list[dict[str, Any]]) -> list[Finding]:
    """Gespeicherte Felder einer Auswertung im Format der Angaben."""
    return [
        Finding(
            key=field["key"],
            label=field["label"],
            kind=FIELD_KINDS.get(field["key"], "text"),
            value=field.get("wert"),
            confidence=float(field.get("konfidenz") or 0),
            reference=field.get("quelle"),
        )
        for field in fields
    ]


def found_deadlines(deadlines: list[dict[str, Any]]) -> list[FoundDeadline]:
    """Gespeicherte Fristen einer Auswertung im Format der Aufgaben."""
    return [
        FoundDeadline(
            description=str(item.get("beschreibung") or ""),
            due_date=date.fromisoformat(item["faellig_am"]) if item.get("faellig_am") else None,
            rule=item.get("regel"),
            calculation=item.get("berechnung"),
            certain=float(item.get("konfidenz") or 0) >= SAFE_CONFIDENCE,
        )
        for item in deadlines
    ]


def found_appointments(appointments: list[ExtractedAppointment]) -> list[FoundAppointment]:
    return [
        FoundAppointment(
            title=item.titel,
            day=date.fromisoformat(item.tag),
            start=item.beginn,
            end=item.ende,
            place=item.ort,
            certain=item.konfidenz >= SAFE_CONFIDENCE,
        )
        for item in appointments
    ]


class ExtractionService:
    """Holt den gelesenen Text eines Uploads aus den Chunks, ruft ``extract`` auf und speichert das Ergebnis."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        model: JsonModel,
        max_chars: int = DEFAULT_MAX_CHARS,
        auto_write: bool = False,
    ) -> None:
        self._session_factory = session_factory
        self._model = model
        self._max_chars = max_chars
        self._auto_write = auto_write
        self._apply_lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._model.model_name

    def set_model(self, name: str) -> None:
        """Wechselt das Modell für alle folgenden Auswertungen (gilt bis zum Neustart)."""
        self._model.model_name = name

    def apply_missing_records(self) -> int:
        """Übernimmt die Angaben schon ausgewerteter Dokumente (einmalig nach dem Umstieg auf F06), nur in PaperMind."""
        with self._session_factory() as session:
            rows = ExtractionRepository(session).done_without_record()
            for row in rows:
                upload = UploadRepository(session).get(row.upload_id)
                if upload is not None and row.doc_type:
                    fields = json.loads(row.result_json or "{}").get("fields", [])
                    RecordService(session).apply(upload, row.doc_type, findings(fields), write=False, backfill=True)
            return len(rows)

    def apply_missing_tasks(self) -> int:
        """Legt für schon ausgewertete Dokumente einmalig die Aufgaben an (Umstieg auf F07), nur in PaperMind."""
        with self._session_factory() as session:
            rows = ExtractionRepository(session).done_without_tasks()
            for row in rows:
                upload = UploadRepository(session).get(row.upload_id)
                if upload is not None and upload.status != UploadStatus.FAILED.value:
                    deadlines = json.loads(row.result_json or "{}").get("deadlines", [])
                    # „Vergangen“ gilt vom Tag der Auswertung aus, der Zeitstempel bleibt darum stehen
                    DeadlineTasks(session).apply(upload, found_deadlines(deadlines), row.updated_at.date())
                flag_modified(row, "updated_at")
                row.tasks_created = True
                session.commit()
            return len(rows)

    def run(self, upload_id: int, *, raise_errors: bool = False, wait_if_offline: bool = False) -> Extraction | None:
        """Extrahiert und speichert. Fehler stehen danach in der Tabelle; mit ``raise_errors`` auch als Ausnahme.

        ``wait_if_offline``: Ist LM Studio aus, bleibt der Stand auf „wartet“, der Aufrufer versucht es später erneut.
        """
        with self._session_factory() as session:
            repo = ExtractionRepository(session)
            chunks = ChunkRepository(session).for_upload(upload_id)
            if not chunks:
                error = ExtractionNotReadyError("Das Dokument wurde noch nicht gelesen (keine Abschnitte).")
                repo.set(upload_id, ExtractionStatus.FAILED, error_text=error.detail, doc_type=None, result_json=None)
                if raise_errors:
                    raise error
                return repo.get(upload_id)
            pages = pages_from_chunks([(c.text, json.loads(c.headings_json), json.loads(c.pages_json)) for c in chunks])
            repo.set(upload_id, ExtractionStatus.RUNNING, error_text=None)
            started = time.perf_counter()
            # Modell für diese Auswertung festhalten: Ein Wechsel mitten drin gilt erst für die nächste
            model = copy.copy(self._model)
            model_name = model.model_name
            try:
                result = extract(pages, model, self._max_chars)
                rejected = self._apply(session, upload_id, result)
            except AppError as error:
                waits = wait_if_offline and isinstance(error, ExtractionOfflineError)
                repo.set(
                    upload_id,
                    ExtractionStatus.WAITING if waits else ExtractionStatus.FAILED,
                    error_text=error.detail,
                    model_name=model_name,
                    seconds=round(time.perf_counter() - started, 1),
                )
                if raise_errors:
                    raise
                return repo.get(upload_id)
            except Exception as error:
                # Unerwartetes (kein AppError): nie auf „läuft“ stehen lassen, sonst fragt die Oberfläche endlos nach
                repo.set(
                    upload_id,
                    ExtractionStatus.FAILED,
                    model_name=model_name,
                    error_text=f"Auswertung gescheitert: {str(error)[:300] or type(error).__name__}",
                    seconds=round(time.perf_counter() - started, 1),
                )
                raise
            if rejected:
                existing = repo.get(upload_id)
                if existing is not None:
                    session.delete(existing)
                    session.commit()
                return None
            return repo.set(
                upload_id,
                ExtractionStatus.DONE,
                doc_type=result.doc_type,
                model_name=result.model_name,
                seconds=result.seconds,
                error_text=None,
                tasks_created=True,
                result_json=json.dumps(result.to_json(), ensure_ascii=False),
            )

    def _apply(self, session: Session, upload_id: int, result: ExtractionResult) -> bool:
        """Übernimmt Angaben und Fristen. ``True``: Paperless hat den Import inzwischen abgelehnt, nichts gilt."""
        # Zwei Auswertungen desselben Dokuments gleichzeitig legten Aufgaben sonst doppelt an
        with self._apply_lock:
            upload = UploadRepository(session).get(upload_id)
            if upload is None:
                return False
            if self._import_rejected(session, upload_id):
                return True
            fields = [asdict(field) for field in result.fields]
            RecordService(session).apply(upload, result.doc_type, findings(fields), write=self._auto_write)
            deadlines = [asdict(deadline) for deadline in result.deadlines]
            DeadlineTasks(session).apply(upload, found_deadlines(deadlines), date.today())
            if result.appointments is not None:
                AppointmentEvents(session).apply(upload, found_appointments(result.appointments), date.today())
            rejected = self._import_rejected(session, upload_id)
            if rejected:
                # Genau währenddessen abgelehnt: Das Aufräumen lief, bevor hier etwas stand
                UploadRepository(session).discard_derived(upload_id, IMPORT_REJECTED_TEXT)
            return rejected

    @staticmethod
    def _import_rejected(session: Session, upload_id: int) -> bool:
        """Während der Auswertung kann Paperless den Import abgelehnt haben; dann wurde alles schon entfernt."""
        session.expire_all()
        upload = UploadRepository(session).get(upload_id)
        return upload is not None and upload.status == UploadStatus.FAILED.value
