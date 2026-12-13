"""Warteschlange: liest hochgeladene Dateien nacheinander und macht sie durchsuchbar.

Ablauf je Upload: Datei liegt im Eingang (``<eingang>/<upload_id>/<dateiname>``) → Lesen (``Reader``) →
``SearchService.index_document``. Der Stand steht in der Tabelle ``lesestand``. Ein einziger Hintergrund-Thread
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

from app.db.models import ReadStatus
from app.db.repositories import ReadStateRepository
from app.services.reading import Reader
from app.services.search import SearchService

logger = logging.getLogger(__name__)


class ReadingQueue:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        reader: Reader,
        search: SearchService,
        inbox_dir: Path,
    ) -> None:
        self._session_factory = session_factory
        self._reader = reader
        self._search = search
        self._inbox = inbox_dir
        self._queue: queue.Queue[int | None] = queue.Queue()
        self._thread: threading.Thread | None = None

    def store(self, upload_id: int, filename: str, content: bytes) -> None:
        """Legt die Datei in den Eingang. Danach ``enqueue`` aufrufen."""
        folder = self._inbox / str(upload_id)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / Path(filename).name).write_bytes(content)

    def has_file(self, upload_id: int) -> bool:
        return any((self._inbox / str(upload_id)).glob("*"))

    def enqueue(self, upload_id: int) -> None:
        with self._session_factory() as session:
            ReadStateRepository(session).set(upload_id, ReadStatus.WAITING, error_text=None)
        self._queue.put(upload_id)

    def start(self) -> None:
        """Startet den Hintergrund-Thread und reiht Unfertiges vom letzten Lauf neu ein."""
        with self._session_factory() as session:
            for upload_id in ReadStateRepository(session).unfinished():
                self._queue.put(upload_id)
        self._thread = threading.Thread(target=self._work, name="lesen", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._queue.put(None)

    def _work(self) -> None:
        while (upload_id := self._queue.get()) is not None:
            try:
                self.process(upload_id)
            except Exception:  # noqa: BLE001  Der Thread darf nie sterben, sonst bleiben alle Uploads auf „wartet“
                logger.exception("Lese-Thread: Upload %s nicht verarbeitet", upload_id)

    def process(self, upload_id: int) -> None:
        """Liest und indexiert einen Upload. Fehler landen im Lesestand, nie als Ausnahme im Thread."""
        with self._session_factory() as session:
            states = ReadStateRepository(session)
            files = sorted((self._inbox / str(upload_id)).glob("*"))
            if not files:
                states.set(upload_id, ReadStatus.FAILED, error_text="Die Datei liegt nicht mehr im Eingang.")
                return
            states.set(upload_id, ReadStatus.READING)
            started = time.perf_counter()
            try:
                doc, pages = self._reader.read(files[0].read_bytes(), files[0].name)
                # Leeres Dokument, z. B. wenn LM Studio aus war: Docling meldet das oft nur als Warnung
                chunks = self._search.index_document(upload_id, doc) if (doc.texts or doc.tables) else 0
            except Exception as error:  # noqa: BLE001  Lesen und Einbetten können auf viele Arten scheitern
                logger.exception("Lesen von Upload %s gescheitert", upload_id)
                states.set(
                    upload_id, ReadStatus.FAILED, seconds=round(time.perf_counter() - started, 1),
                    error_text=f"Lesen gescheitert: {str(error)[:300] or type(error).__name__}",
                )
                return
            seconds = round(time.perf_counter() - started, 1)
            if chunks == 0:
                states.set(upload_id, ReadStatus.FAILED, pages=pages, chunks=0, seconds=seconds,
                           error_text="Kein Text erkannt.")
                return
            states.set(upload_id, ReadStatus.DONE, pages=pages, chunks=chunks, seconds=seconds, error_text=None)
            logger.info("Upload %s durchsuchbar: %d Seiten, %d Abschnitte, %.1f s", upload_id, pages, chunks, seconds)
