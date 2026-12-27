"""Modelle freigeben: Sperre, Leerlauf-Erkennung und automatisches Auswerfen nach Leerlauf.

Solange die App benutzt wird, bleiben die Modelle geladen (keine Ladezeit pro Frage). Nach ``MODEL_IDLE_MINUTES``
ohne Frage, Upload, Lesen und Auswerten wirft das Backend sie aus, damit der Arbeitsspeicher frei wird.
"""

import logging
import threading
import time

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Extraction, ExtractionStatus, ReadState, ReadStatus
from app.errors import AppError
from app.features.llm.model_choice import ModelManager

logger = logging.getLogger("papermind")

# Immer nur ein Laden oder Auswerfen gleichzeitig (zwei Browser-Tabs würden sich sonst gegenseitig entladen)
switch_lock = threading.Lock()

CHECK_SECONDS = 30


def is_busy(session: Session) -> bool:
    """Wird gerade gelesen oder ausgewertet (oder wartet ein Upload darauf)?"""
    reading = session.scalar(
        select(ReadState.upload_id)
        .where(ReadState.status.in_([ReadStatus.WAITING.value, ReadStatus.READING.value]))
        .limit(1)
    )
    extracting = session.scalar(
        select(Extraction.upload_id).where(Extraction.status == ExtractionStatus.RUNNING.value).limit(1)
    )
    return reading is not None or extracting is not None


class ModelIdleWatcher:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        manager: ModelManager,
        minutes: int,
        check_seconds: float = CHECK_SECONDS,
    ) -> None:
        self._session_factory = session_factory
        self._manager = manager
        self._seconds = minutes * 60
        self._check = check_seconds
        self._last_activity = time.monotonic()
        self._ejected = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def touch(self) -> None:
        """Es wurde etwas getan (Frage, Modellwahl): Der Leerlauf beginnt von vorn."""
        self._last_activity = time.monotonic()
        self._ejected = False

    def mark_ejected(self) -> None:
        """Die Modelle wurden von Hand ausgeworfen: Nicht noch einmal auswerfen, bis wieder etwas getan wird."""
        self._ejected = True

    def start(self) -> None:
        if self._seconds <= 0 or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="model-idle", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(5)

    def _run(self) -> None:
        while not self._stop.wait(self._check):
            self.check()

    def check(self) -> bool:
        """Wirft die Modelle aus, wenn lange nichts war. ``True``, wenn es ausgeworfen hat."""
        with self._session_factory() as session:
            if is_busy(session):
                self.touch()
                return False
        if self._ejected or time.monotonic() - self._last_activity < self._seconds:
            return False
        if not switch_lock.acquire(blocking=False):
            return False
        try:
            with self._session_factory() as session:
                if is_busy(session):
                    return False
            self._manager.eject()
            self._ejected = True
            logger.info("Modelle nach Leerlauf ausgeworfen.")
            return True
        except AppError as error:
            logger.warning("Auswerfen nach Leerlauf gescheitert: %s", error.detail)
            self._ejected = True  # nicht jede halbe Minute neu versuchen; die nächste Aktivität setzt es zurück
            return False
        finally:
            switch_lock.release()
