"""Warteschlange: liest hochgeladene Dateien nacheinander und macht sie durchsuchbar.

Ablauf je Upload: Datei liegt im Eingang (``<eingang>/<upload_id>/<dateiname>``) → Lesen (``Reader``) → bei mehreren
Seiten in Dokumente trennen (``StackService``) → ``SearchService.index_document`` → optional KI-Extraktion
(``ExtractionService``, Typ und Felder).
Der Stand steht in der Tabelle ``lesestand``. Ein einziger Hintergrund-Thread arbeitet die Aufträge ab,
weil das Lesemodell ohnehin nur ein Dokument auf einmal gut schafft.
Beim Start werden Aufträge, die beim letzten Beenden noch warteten oder liefen, neu eingereiht. Ist LM Studio aus,
warten die Aufträge mit Begründung und kommen alle ``retry_seconds`` erneut dran.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ExtractionStatus, ReadStatus, UploadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.features.extraction.model import ExtractionOfflineError
from app.features.extraction.service import ExtractionService
from app.features.reading.reader import Reader, ReaderUnavailableError
from app.features.search.service import SearchService
from app.features.splitting.service import StackService
from app.inbox import Inbox

logger = logging.getLogger(__name__)

IMPORT_FAILED_TEXT = "Nicht gelesen: Paperless hat den Import abgelehnt (z. B. Duplikat)."
RETRY_SECONDS = 30.0


class ReadingQueue:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        reader: Reader,
        search: SearchService,
        inbox_dir: Path,
        extractor: ExtractionService | None = None,
        retry_seconds: float = RETRY_SECONDS,
        stacks: StackService | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._reader = reader
        self._search = search
        self._inbox = Inbox(inbox_dir)
        self._extractor = extractor
        self._stacks = stacks
        if stacks is not None:
            stacks.enqueue = self.enqueue
        self._queue: queue.Queue[int | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._stopping = threading.Event()
        # Uploads, die nur gelesen, aber nicht ausgewertet werden sollen (z. B. aus Paperless nachgelesene Dokumente)
        self._no_extract: set[int] = set()
        # Warten auf LM Studio. Nur der Lese-Thread fasst das an
        self._later: list[int] = []
        self._retry_seconds = retry_seconds
        self._retry_at = 0.0

    def store(self, upload_id: int, filename: str, content: bytes) -> None:
        """Legt die Datei in den Eingang. Danach ``enqueue`` aufrufen."""
        self._inbox.store(upload_id, filename, content)

    def has_file(self, upload_id: int) -> bool:
        return self._inbox.file(upload_id) is not None

    def enqueue(self, upload_id: int, *, extract: bool = True) -> None:
        if not extract:
            self._no_extract.add(upload_id)
        with self._session_factory() as session:
            ReadStateRepository(session).set(upload_id, ReadStatus.WAITING, error_text=None)
        self._queue.put(upload_id)

    def enqueue_extraction(self, upload_id: int) -> None:
        """Wertet einen schon gelesenen Upload erneut aus."""
        with self._session_factory() as session:
            ExtractionRepository(session).set(upload_id, ExtractionStatus.WAITING, error_text=None)
        self._queue.put(upload_id)

    def start(self) -> None:
        """Startet den Hintergrund-Thread und reiht Unfertiges vom letzten Lauf neu ein."""
        with self._session_factory() as session:
            pending = ReadStateRepository(session).unfinished()
            extractions = ExtractionRepository(session)
            if self._extractor is not None:
                pending += [upload_id for upload_id in extractions.resume_running() if upload_id not in pending]
            else:
                extractions.fail_running("Unterbrochen, weil das Backend neu gestartet wurde.")
        for upload_id in pending:
            self._queue.put(upload_id)
        self._thread = threading.Thread(target=self._work, name="lesen", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 10) -> None:
        """Beendet den Thread nach dem laufenden Auftrag und wartet höchstens ``timeout`` Sekunden.

        Wartende Aufträge bleiben auf „wartet“ und werden beim nächsten Start neu eingereiht. Läuft gerade ein langes
        Lesen, endet der Thread mit dem Prozess (Daemon). Der Auftrag steht dann auf „liest“ und kommt neu dran.
        """
        self._stopping.set()
        self._queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout)
            if self._thread.is_alive():
                logger.warning("Lese-Thread läuft beim Beenden noch, der Auftrag wird beim nächsten Start wiederholt.")

    def _work(self) -> None:
        while not self._stopping.is_set():
            try:
                pause = max(self._retry_at - time.monotonic(), 0) if self._later else None
                upload_id = self._queue.get(timeout=pause)
            except queue.Empty:
                waiting, self._later = self._later, []
                for later in waiting:
                    self._queue.put(later)
                continue
            if upload_id is None or self._stopping.is_set():
                return
            try:
                self.process(upload_id)
            except Exception:
                logger.exception("Lese-Thread: Upload %s nicht verarbeitet", upload_id)

    def _wait_for_model(self, upload_id: int, reason: str) -> None:
        if not self._later:
            self._retry_at = time.monotonic() + self._retry_seconds
        self._later.append(upload_id)
        logger.warning("Upload %s wartet: %s", upload_id, reason)

    @staticmethod
    def _import_failed(session: Session, upload_id: int) -> bool:
        """Hat Paperless den Import abgelehnt? Frisch aus der Datenbank, der Stand ändert sich im Hintergrund."""
        session.expire_all()
        upload = UploadRepository(session).get(upload_id)
        return upload is not None and upload.status == UploadStatus.FAILED.value

    def process(self, upload_id: int) -> None:
        """Liest, indexiert und wertet einen Upload aus. Fehler landen im Stand, nie als Ausnahme im Thread."""
        extractor = None if upload_id in self._no_extract else self._extractor
        with self._session_factory() as session:
            state = ReadStateRepository(session).get(upload_id)
            row = ExtractionRepository(session).get(upload_id)
        already_read = state is not None and state.status == ReadStatus.DONE.value
        if already_read and (row is None or row.status != ExtractionStatus.WAITING.value):
            return
        try:
            if not already_read and not self._read(upload_id, will_extract=extractor is not None):
                return
        except (ReaderUnavailableError, ExtractionOfflineError) as error:
            with self._session_factory() as session:
                ReadStateRepository(session).set(upload_id, ReadStatus.WAITING, error_text=error.detail)
            self._wait_for_model(upload_id, error.detail)
            return
        self._no_extract.discard(upload_id)
        if extractor is not None:
            self._extract(extractor, upload_id)

    def _read(self, upload_id: int, *, will_extract: bool) -> bool:
        """Liest und indexiert. ``True``, wenn das Dokument danach durchsuchbar ist."""
        with self._session_factory() as session:
            states = ReadStateRepository(session)
            file = self._inbox.file(upload_id)
            if file is None:
                states.set(upload_id, ReadStatus.FAILED, error_text="Die Datei liegt nicht mehr im Eingang.")
                return False
            if self._import_failed(session, upload_id):
                states.set(upload_id, ReadStatus.FAILED, error_text=IMPORT_FAILED_TEXT)
                return False
            states.set(upload_id, ReadStatus.READING, error_text=None)
            started = time.perf_counter()
            try:
                saved = self._stacks.saved_reading(upload_id) if self._stacks is not None else None
                doc, pages = saved or self._reader.read(file.read_bytes(), file.name)
                if self._stacks is not None and not self._stacks.is_one_document(upload_id, doc, pages):
                    # Die einzelnen Dokumente sind eigene Uploads oder der Mensch entscheidet erst
                    states.set(upload_id, ReadStatus.DONE, pages=pages, chunks=0, error_text=None)
                    return False
                # Paperless kann den Import während des Lesens abgelehnt haben (z. B. Duplikat): dann nicht indexieren
                if self._import_failed(session, upload_id):
                    states.set(upload_id, ReadStatus.FAILED, error_text=IMPORT_FAILED_TEXT)
                    return False
                chunks = self._search.index_document(upload_id, doc) if (doc.texts or doc.tables) else 0
            except (ReaderUnavailableError, ExtractionOfflineError):
                raise
            except Exception as error:
                logger.exception("Lesen von Upload %s gescheitert", upload_id)
                states.set(
                    upload_id,
                    ReadStatus.FAILED,
                    seconds=round(time.perf_counter() - started, 1),
                    error_text=f"Lesen gescheitert: {str(error)[:300] or type(error).__name__}",
                )
                if self._stacks is not None:
                    self._stacks.ask_human(upload_id)
                return False
            seconds = round(time.perf_counter() - started, 1)
            if chunks == 0:
                error_text = "Kein Text erkannt."
                states.set(upload_id, ReadStatus.FAILED, pages=pages, chunks=0, seconds=seconds, error_text=error_text)
                return False
            if will_extract:
                # Vor „gelesen“ setzen: die Oberfläche sieht nie „gelesen, aber keine Auswertung“ und fragt weiter nach
                ExtractionRepository(session).set(upload_id, ExtractionStatus.RUNNING, error_text=None)
            states.set(upload_id, ReadStatus.DONE, pages=pages, chunks=chunks, seconds=seconds, error_text=None)
            logger.info("Upload %s durchsuchbar: %d Seiten, %d Abschnitte, %.1f s", upload_id, pages, chunks, seconds)
            return True

    def _extract(self, extractor: ExtractionService, upload_id: int) -> None:
        """Scheitert die Extraktion, bleibt der Upload trotzdem durchsuchbar (Fehler steht in ``extraktion``)."""
        try:
            row = extractor.run(upload_id, wait_if_offline=True)
        except Exception as error:
            logger.exception("Extraktion von Upload %s gescheitert", upload_id)
            with self._session_factory() as session:
                row = ExtractionRepository(session).set(
                    upload_id,
                    ExtractionStatus.FAILED,
                    error_text=f"Auswertung gescheitert: {str(error)[:300] or type(error).__name__}",
                )
        if row is not None and row.status == ExtractionStatus.WAITING.value:
            self._wait_for_model(upload_id, row.error_text or "")
            return
        logger.info(
            "Upload %s Extraktion: %s (%s s)", upload_id, row.status if row else "?", row.seconds if row else "-"
        )
