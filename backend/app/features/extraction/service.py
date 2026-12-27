"""Auswertung eines Uploads: Text holen, auswerten, Ergebnis speichern."""

from __future__ import annotations

import copy
import json
import time
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Extraction, ExtractionStatus, UploadStatus
from app.db.repositories.chunks import ChunkRepository
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import AppError
from app.features.extraction.model import JsonModel
from app.features.extraction.result import DEFAULT_MAX_CHARS, SAFE, extract
from app.features.extraction.text import pages_from_chunks
from app.features.persons.service import PersonService


class ExtractionNotReadyError(AppError):
    """Der Upload wurde noch nicht gelesen, es gibt keinen Text."""

    status_code = 409
    code = "not_read"


class ExtractionService:
    """Holt den gelesenen Text eines Uploads aus den Chunks, ruft ``extract`` auf und speichert das Ergebnis."""

    def __init__(
        self, session_factory: sessionmaker[Session], model: JsonModel, max_chars: int = DEFAULT_MAX_CHARS
    ) -> None:
        self._session_factory = session_factory
        self._model = model
        self._max_chars = max_chars

    @property
    def model_name(self) -> str:
        return self._model.model_name

    def set_model(self, name: str) -> None:
        """Wechselt das Modell für alle folgenden Auswertungen (gilt bis zum Neustart)."""
        self._model.model_name = name

    def assign_missing_persons(self) -> int:
        """Ordnet schon ausgewertete Dokumente ohne Zuordnung einer Person zu (einmalig nach dem Umstieg auf F14)."""
        with self._session_factory() as session:
            rows = ExtractionRepository(session).done_without_person()
            for row in rows:
                fields = json.loads(row.result_json or "{}").get("fields", [])
                recipient: dict[str, Any] = next((f for f in fields if f.get("key") == "empfaenger"), {})
                certain = float(recipient.get("konfidenz") or 0) >= SAFE
                PersonService(session).assign(row.upload_id, recipient.get("wert"), certain=certain)
            return len(rows)

    def run(self, upload_id: int, *, raise_errors: bool = False) -> Extraction | None:
        """Extrahiert und speichert. Fehler stehen danach in der Tabelle; mit ``raise_errors`` auch als Ausnahme."""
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
                rejected = self._import_rejected(session, upload_id)
                if not rejected:
                    recipient = next((f for f in result.fields if f.key == "empfaenger"), None)
                    PersonService(session).assign(
                        upload_id,
                        recipient.wert if recipient else None,
                        certain=recipient is not None and recipient.konfidenz >= SAFE,
                    )
            except AppError as error:
                repo.set(
                    upload_id,
                    ExtractionStatus.FAILED,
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
                result_json=json.dumps(result.to_json(), ensure_ascii=False),
            )

    @staticmethod
    def _import_rejected(session: Session, upload_id: int) -> bool:
        """Während der Auswertung kann Paperless den Import abgelehnt haben; dann wurde alles schon entfernt."""
        session.expire_all()
        upload = UploadRepository(session).get(upload_id)
        return upload is not None and upload.status == UploadStatus.FAILED.value
