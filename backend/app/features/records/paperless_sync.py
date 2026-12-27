"""Trägt vorgemerkte Angaben in Paperless ein, im Hintergrund und mit Wiederholung (F06).

Die Warteliste nennt nur, *welche* Angabe fehlt. Eingetragen wird immer der Wert, der gerade gilt. Ist Paperless aus,
bleibt alles stehen und wird später nachgeholt, auch nach einem Neustart.
"""

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import PaperlessQueueItem, Upload, UploadStatus
from app.db.repositories.changes import PERSON_KEY, ChangeRepository
from app.db.repositories.persons import PersonRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError, PaperlessError, PaperlessUnreachableError
from app.paperless.client import PROTECTED_DOCUMENT_IDS, PaperlessClient
from app.paperless.stores import PaperlessNames

logger = logging.getLogger(__name__)

POLL_SECONDS = 2.0
UNREACHABLE_PAUSE = 15.0
REJECTED_PAUSE = 300.0

# Angabe -> Feld am Dokument in Paperless
BUILT_IN = {"typ": "document_type", "absender": "correspondent", "dokumentdatum": "created", "titel": "title"}
# Angabe -> eigenes Feld in Paperless (Name, Art). PaperMind legt fehlende Felder an
CUSTOM = {
    PERSON_KEY: ("Person", "string"),
    "gesamtbetrag": ("Betrag", "monetary"),
    "zusammenfassung": ("Zusammenfassung", "longtext"),
}

# Mehr nimmt Paperless in Titel und eigenen Textfeldern nicht an
PAPERLESS_TEXT_LENGTH = 128
AND_OTHERS = " u. a."

RefreshUpload = Callable[[Upload, UploadRepository], Awaitable[object]]


class PaperlessSync:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        paperless: PaperlessClient,
        names: PaperlessNames,
        refresh: RefreshUpload,
        title_prefix: str = "",
    ) -> None:
        self._session_factory = session_factory
        self._paperless = paperless
        self._names = names
        self._refresh = refresh
        self._title_prefix = title_prefix
        # Abgelehnte Dokumente nicht im Sekundentakt wiederholen
        self._retry_at: dict[int, float] = {}

    async def run(self) -> None:
        """Läuft, bis die Aufgabe beim Beenden abgebrochen wird."""
        while True:
            pause = POLL_SECONDS
            try:
                await self.flush()
            except PaperlessUnreachableError:
                pause = UNREACHABLE_PAUSE
            except Exception:
                logger.exception("Eintragen in Paperless gescheitert")
                pause = UNREACHABLE_PAUSE
            await asyncio.sleep(pause)

    async def flush(self) -> None:
        """Ein Durchgang über alles Wartende. Wirft nur, wenn Paperless nicht erreichbar ist."""
        with self._session_factory() as session:
            changes = ChangeRepository(session)
            for upload_id, items in changes.waiting().items():
                if self._retry_at.get(upload_id, 0.0) > time.monotonic():
                    continue
                try:
                    await self._write(session, upload_id, items)
                    self._retry_at.pop(upload_id, None)
                except PaperlessError as error:
                    session.rollback()
                    unreachable = isinstance(error, PaperlessUnreachableError)
                    # Ist Paperless aus, warten alle aus demselben Grund
                    for item in changes.all_waiting() if unreachable else changes.waiting_for(upload_id):
                        item.error_text = error.detail
                    session.commit()
                    if unreachable:
                        raise
                    logger.warning("Paperless nimmt Angaben zu Upload %s nicht an: %s", upload_id, error.detail)
                    self._retry_at[upload_id] = time.monotonic() + REJECTED_PAUSE

    async def _write(self, session: Session, upload_id: int, items: list[PaperlessQueueItem]) -> None:
        changes, uploads = ChangeRepository(session), UploadRepository(session)
        seen = {item.key: item.queued_at for item in items}
        upload = uploads.get(upload_id)
        if upload is not None and upload.status == UploadStatus.PROCESSING.value:
            await self._refresh(upload, uploads)
        if upload is None or upload.status == UploadStatus.FAILED.value:
            changes.finish(upload_id, seen)
        elif upload.paperless_doc_id in PROTECTED_DOCUMENT_IDS:
            # Musterbescheide bleiben in Paperless unverändert, die Angaben gelten nur in PaperMind
            changes.finish(upload_id, seen)
        elif upload.paperless_doc_id is not None:
            try:
                await self._update_document(session, upload_id, upload.paperless_doc_id, list(seen))
            except NotFoundError:
                logger.warning("Dokument %s gibt es in Paperless nicht mehr", upload.paperless_doc_id)
            changes.finish(upload_id, seen)
        session.commit()

    async def _update_document(self, session: Session, upload_id: int, document_id: int, keys: list[str]) -> None:
        document = await self._paperless.get_document(document_id)
        custom = {entry["field"]: entry["value"] for entry in document.get("custom_fields") or []}
        patch: dict[str, Any] = {}
        originals: dict[str, Any] = {}
        own_custom: set[int] = set()
        for key in keys:
            if key in BUILT_IN:
                current = document.get(BUILT_IN[key])
            else:
                field_id = await self._names.custom_field_id(*CUSTOM[key])
                current = custom.get(field_id)
            wanted, known = await self._wanted(session, upload_id, key)
            if not known or wanted == current:
                continue
            originals[key] = current
            if key in BUILT_IN:
                patch[BUILT_IN[key]] = wanted
            else:
                own_custom.add(field_id)
                custom[field_id] = wanted
        if own_custom:
            # Paperless ersetzt die ganze Liste, darum gehen auch fremde Felder mit, selbst leere
            patch["custom_fields"] = [
                {"field": k, "value": v} for k, v in custom.items() if v is not None or k not in own_custom
            ]
        # Vor dem Schreiben festhalten, sonst ginge der alte Stand bei einem Abbruch verloren. Erst hier und in einem
        # Zug: Mit offener Änderung auf Paperless zu warten, sperrte die Datenbank für alle anderen
        for key, value in originals.items():
            ChangeRepository(session).remember_original(upload_id, key, value)
        session.commit()
        if patch:
            await self._paperless.update_document(document_id, patch)
            logger.info("Dokument %s in Paperless ergänzt: %s", document_id, ", ".join(sorted(patch)))

    async def _wanted(self, session: Session, upload_id: int, key: str) -> tuple[Any, bool]:
        """Wert für Paperless und ob es einen gibt. Gilt in PaperMind nichts mehr, der Stand von davor."""
        value = self._current(session, upload_id, key)
        if value is not None:
            return await self._translate(key, value), True
        original = ChangeRepository(session).original(upload_id, key)
        return (json.loads(original.value_json), True) if original is not None else (None, False)

    @staticmethod
    def _current(session: Session, upload_id: int, key: str) -> str | None:
        if key == PERSON_KEY:
            persons = PersonRepository(session)
            link = persons.link(upload_id)
            names = [person.name for person in persons.owners(upload_id)] if link and link.mirrored else []
            return join_names(names, PAPERLESS_TEXT_LENGTH) if names else None
        field = RecordRepository(session).field(upload_id, key)
        return field.value if field is not None and field.mirrored else None

    async def _translate(self, key: str, value: str) -> Any:
        if key == "typ":
            return await self._names.document_type_id(value)
        if key == "absender":
            return await self._names.correspondent_id(value)
        if key == "titel":
            return f"{self._title_prefix}{value}"[:PAPERLESS_TEXT_LENGTH]
        if key == "gesamtbetrag":
            return f"EUR{value}"
        return value


def join_names(names: list[str], limit: int) -> str:
    """„Erika Mustermann, Max Mustermann“. Passen nicht alle hinein, endet es mit „u. a.“ statt mitten im Namen."""
    text = ", ".join(names)
    while len(text) > limit and len(names) > 1:
        names = names[:-1]
        text = ", ".join(names) + AND_OTHERS
    return text[:limit]
