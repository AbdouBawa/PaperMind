"""Warteschlange: liest hochgeladene Dateien nacheinander und macht sie durchsuchbar.

Ablauf je Upload: Datei liegt im Eingang (``<eingang>/<upload_id>/<dateiname>``) → Lesen (``Reader``) →
``SearchService.index_document`` → optional KI-Extraktion (``ExtractionService``, Typ und Felder). Der Stand steht in der Tabelle ``lesestand``. Ein einziger Hintergrund-Thread
arbeitet die Aufträge ab, weil das Lesemodell ohnehin nur ein Dokument auf einmal gut schafft.
Beim Start werden Aufträge, die beim letzten Beenden noch warteten oder liefen, neu eingereiht.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ExtractionStatus, ReadStatus, UploadStatus
from app.db.repositories import ExtractionRepository, ReadStateRepository, UploadRepository
from app.services.extraction import ExtractionService
from app.services.reading import Reader
from app.services.search import SearchService

logger = logging.getLogger(__name__)

IMPORT_FAILED_TEXT = "Nicht gelesen: Paperless hat den Import abgelehnt (z. B. Duplikat)."


class ReadingQueue:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        reader: Reader,
        search: SearchService,
        inbox_dir: Path,
        extractor: ExtractionService | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._reader = reader
        self._search = search
        self._inbox = inbox_dir
        self._extractor = extractor
        self._queue: queue.Queue[int | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._stopping = threading.Event()
        # Uploads, die nur gelesen, aber nicht ausgewertet werden sollen (z. B. aus Paperless nachgelesene Dokumente)
        self._no_extract: set[int] = set()

    def store(self, upload_id: int, filename: str, content: bytes) -> None:
        """Legt die Datei in den Eingang. Danach ``enqueue`` aufrufen."""
        folder = self._inbox / str(upload_id)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / Path(filename).name).write_bytes(content)

    def has_file(self, upload_id: int) -> bool:
        return any((self._inbox / str(upload_id)).glob("*"))

    def enqueue(self, upload_id: int, *, extract: bool = True) -> None:
        if not extract:
            self._no_extract.add(upload_id)
        with self._session_factory() as session:
            ReadStateRepository(session).set(upload_id, ReadStatus.WAITING, error_text=None)
        self._queue.put(upload_id)

    def start(self) -> None:
        """Startet den Hintergrund-Thread und reiht Unfertiges vom letzten Lauf neu ein.

        Auswertungen, die beim Beenden noch liefen, werden nicht wiederholt, sondern als unterbrochen markiert
        (nachholen mit ``POST /api/uploads/{id}/extract``). Sonst stünden sie für immer auf „läuft“.
        """
        with self._session_factory() as session:
            for upload_id in ReadStateRepository(session).unfinished():
                self._queue.put(upload_id)
            ExtractionRepository(session).fail_running("Unterbrochen, weil das Backend neu gestartet wurde.")
        self._thread = threading.Thread(target=self._work, name="lesen", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 10) -> None:
        """Beendet den Thread nach dem laufenden Auftrag und wartet höchstens ``timeout`` Sekunden.

        Wartende Aufträge bleiben auf „wartet“ und werden beim nächsten Start neu eingereiht. Läuft gerade ein langes
        Lesen, endet der Thread mit dem Prozess (Daemon); der Auftrag steht dann auf „liest“ und kommt ebenfalls neu dran.
        """
        self._stopping.set()
        self._queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout)
            if self._thread.is_alive():
                logger.warning("Lese-Thread läuft beim Beenden noch, der Auftrag wird beim nächsten Start wiederholt.")

    def _work(self) -> None:
        while (upload_id := self._queue.get()) is not None and not self._stopping.is_set():
            try:
                self.process(upload_id)
            except Exception:  # noqa: BLE001  Der Thread darf nie sterben, sonst bleiben alle Uploads auf „wartet“
                logger.exception("Lese-Thread: Upload %s nicht verarbeitet", upload_id)

    @staticmethod
    def _import_failed(session: Session, upload_id: int) -> bool:
        """Hat Paperless den Import abgelehnt? Frisch aus der Datenbank, der Stand ändert sich im Hintergrund."""
        session.expire_all()
        upload = UploadRepository(session).get(upload_id)
        return upload is not None and upload.status == UploadStatus.FAILED.value

    def process(self, upload_id: int) -> None:
        """Liest und indexiert einen Upload. Fehler landen im Lesestand, nie als Ausnahme im Thread."""
        extractor = None if upload_id in self._no_extract else self._extractor
        self._no_extract.discard(upload_id)
        with self._session_factory() as session:
            states = ReadStateRepository(session)
            files = sorted((self._inbox / str(upload_id)).glob("*"))
            if not files:
                states.set(upload_id, ReadStatus.FAILED, error_text="Die Datei liegt nicht mehr im Eingang.")
                return
            if self._import_failed(session, upload_id):
                states.set(upload_id, ReadStatus.FAILED, error_text=IMPORT_FAILED_TEXT)
                return
            states.set(upload_id, ReadStatus.READING)
            started = time.perf_counter()
            try:
                doc, pages = self._reader.read(files[0].read_bytes(), files[0].name)
                # Paperless kann den Import während des Lesens abgelehnt haben (z. B. Duplikat): dann nicht indexieren
                if self._import_failed(session, upload_id):
                    states.set(upload_id, ReadStatus.FAILED, error_text=IMPORT_FAILED_TEXT)
                    return
                # Leeres Dokument, z. B. wenn LM Studio aus war: Docling meldet das oft nur als Warnung
                chunks = self._search.index_document(upload_id, doc) if (doc.texts or doc.tables) else 0
            except Exception as error:  # noqa: BLE001  Lesen und Einbetten können auf viele Arten scheitern
                logger.exception("Lesen von Upload %s gescheitert", upload_id)
                states.set(
                    upload_id,
                    ReadStatus.FAILED,
                    seconds=round(time.perf_counter() - started, 1),
                    error_text=f"Lesen gescheitert: {str(error)[:300] or type(error).__name__}",
                )
                return
            seconds = round(time.perf_counter() - started, 1)
            if chunks == 0:
                states.set(
                    upload_id,
                    ReadStatus.FAILED,
                    pages=pages,
                    chunks=0,
                    seconds=seconds,
                    error_text="Kein Text erkannt.",
                )
                return
            if extractor is not None:
                # Vor „gelesen“ setzen: die Oberfläche sieht nie „gelesen, aber keine Auswertung“ und fragt weiter nach
                ExtractionRepository(session).set(upload_id, ExtractionStatus.RUNNING, error_text=None)
            states.set(upload_id, ReadStatus.DONE, pages=pages, chunks=chunks, seconds=seconds, error_text=None)
            logger.info("Upload %s durchsuchbar: %d Seiten, %d Abschnitte, %.1f s", upload_id, pages, chunks, seconds)
        if extractor is not None:
            # Scheitert die Extraktion, bleibt der Upload trotzdem durchsuchbar (Fehler steht in ``extraktion``)
            try:
                row = extractor.run(upload_id)
            except Exception as error:  # noqa: BLE001  ``run`` fängt nur AppError; sonst hinge „läuft“ für immer
                logger.exception("Extraktion von Upload %s gescheitert", upload_id)
                with self._session_factory() as session:
                    row = ExtractionRepository(session).set(
                        upload_id,
                        ExtractionStatus.FAILED,
                        error_text=f"Auswertung gescheitert: {str(error)[:300] or type(error).__name__}",
                    )
            logger.info(
                "Upload %s Extraktion: %s (%s s)", upload_id, row.status if row else "?", row.seconds if row else "-"
            )
