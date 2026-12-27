"""Überwacht den Scan-Ordner und nimmt fertige Dateien in den Eingang (F01).

Reihenfolge je Datei: Eintrag und Kopie im Eingang festschreiben, dann das Original nach ``erledigt`` verschieben. Bis
dahin steht der Dateiname am Upload (``scan_file``). Endet das Backend dazwischen, wird nur das Verschieben nachgeholt.
Gelöscht wird nie etwas.
"""

import asyncio
import hashlib
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ScanNoticeKind, utc_now
from app.db.repositories.scan_notices import ScanNoticeRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import AppError, NotFoundError
from app.features.reading.reader import file_problem
from app.features.uploads.file_validation import ValidatedFile, validate_file
from app.features.uploads.handover import PaperlessHandover
from app.features.uploads.intake import Intake

logger = logging.getLogger(__name__)

DONE_FOLDER = "erledigt"
FAILED_FOLDER = "fehler"
POLL_SECONDS = 2.0
ERROR_PAUSE = 15.0
# So lange müssen Größe und Änderungszeit gleich bleiben, bevor PaperMind die Datei anfasst
STABLE_SECONDS = 4.0
# Lässt sie sich dann nicht öffnen, kann ein Kopiervorgang stocken: Erst nach dieser Zeit gilt sie als kaputt
BROKEN_AFTER_SECONDS = 30.0
KNOWN_SHOWN_FOR = timedelta(hours=24)

IGNORED_PREFIXES = (".", "~$")
IGNORED_SUFFIXES = {".tmp", ".part", ".partial", ".filepart", ".crdownload", ".download"}
IGNORED_NAMES = {"thumbs.db", "desktop.ini"}


@dataclass(frozen=True)
class _Seen:
    size: int
    modified: int
    since: float


@dataclass(frozen=True)
class ScanNoticeInfo:
    id: int
    filename: str
    kind: ScanNoticeKind
    text: str
    paperless_doc_id: int | None
    created_at: datetime


@dataclass(frozen=True)
class ScanOverview:
    enabled: bool
    # Warum der Ordner gerade nicht überwacht wird
    problem: str | None
    # Dateien, die noch kopiert oder geprüft werden
    pending: int
    notices: list[ScanNoticeInfo]


def folder_problem(folder: Path) -> str | None:
    """Warum sich der Ordner nicht überwachen lässt, sonst ``None``."""
    if not folder.is_absolute():
        return "SCAN_FOLDER muss ein vollständiger Pfad sein, z. B. /Users/name/Scans."
    if "consume" in {part.casefold() for part in folder.resolve().parts}:
        return "SCAN_FOLDER darf nicht der consume-Ordner von Paperless sein, sonst greifen beide nach derselben Datei."
    if not folder.is_dir():
        return f"Den Scan-Ordner {folder} gibt es nicht. Bitte anlegen oder SCAN_FOLDER in backend/.env berichtigen."
    if not os.access(folder, os.R_OK | os.W_OK | os.X_OK):
        return f"PaperMind darf im Scan-Ordner {folder} nicht lesen und schreiben."
    for name in (DONE_FOLDER, FAILED_FOLDER):
        if (folder / name).exists() and not (folder / name).is_dir():
            return f"Im Scan-Ordner liegt eine Datei namens „{name}“. PaperMind braucht dort einen Unterordner."
    return None


def _ignored(name: str) -> bool:
    return (
        name.startswith(IGNORED_PREFIXES)
        or name.lower() in IGNORED_NAMES
        or Path(name).suffix.lower() in IGNORED_SUFFIXES
    )


def _free_path(folder: Path, name: str) -> Path:
    """Freier Name im Zielordner: „scan.pdf“, „scan (2).pdf“ und so weiter."""
    folder.mkdir(exist_ok=True)
    target, number = folder / name, 1
    while target.exists():
        number += 1
        target = folder / f"{Path(name).stem} ({number}){Path(name).suffix}"
    return target


class ScanFolder:
    def __init__(
        self,
        folder: str,
        session_factory: sessionmaker[Session],
        intake: Intake,
        handover: PaperlessHandover,
        max_bytes: int,
        *,
        duplex: bool = False,
    ) -> None:
        self._folder = Path(folder).expanduser() if folder else None
        self._session_factory = session_factory
        self._intake = intake
        self._handover = handover
        self._max_bytes = max_bytes
        self._duplex = duplex
        self._seen: dict[str, _Seen] = {}
        self._reported: str | None = None

    async def run(self) -> None:
        """Läuft, bis die Aufgabe beim Beenden abgebrochen wird."""
        while self._folder is not None:
            pause = POLL_SECONDS
            try:
                await self.run_once()
            except Exception:
                logger.exception("Scan-Ordner: Durchgang gescheitert")
                pause = ERROR_PAUSE
            await asyncio.sleep(pause)

    async def run_once(self) -> None:
        """Ein Durchgang. Dateiarbeit läuft in einem Thread, damit die Oberfläche nicht wartet."""
        folder = self._folder
        if folder is None:
            return
        problem = await asyncio.to_thread(folder_problem, folder)
        if problem != self._reported:
            self._reported = problem
            if problem:
                logger.error("Scan-Ordner wird nicht überwacht: %s", problem)
            else:
                logger.info("Scan-Ordner wird überwacht: %s", folder)
        if problem:
            return
        await asyncio.to_thread(self._finish_moves, folder)
        for path in await asyncio.to_thread(self._settled, folder):
            try:
                file = await asyncio.to_thread(self._check, folder, path)
                if file is not None:
                    await self._take(folder, path, file)
            except OSError as error:
                # Eine Datei, die sich nicht verschieben lässt, hält die anderen nicht auf
                logger.warning("Scan %s: später erneut (%s)", path.name, error)
                self._seen.pop(path.name, None)

    # ------------------------------------------------------------ Fertig geschrieben?

    def _settled(self, folder: Path) -> list[Path]:
        """Dateien, die sich seit einigen Sekunden nicht verändert haben."""
        now = time.monotonic()
        current: dict[str, _Seen] = {}
        for path in self._candidates(folder):
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            seen = self._seen.get(path.name)
            if seen is None or (seen.size, seen.modified) != (stat.st_size, stat.st_mtime_ns):
                seen = _Seen(stat.st_size, stat.st_mtime_ns, now)
            current[path.name] = seen
        self._seen = current
        return [folder / name for name, seen in current.items() if now - seen.since >= STABLE_SECONDS]

    @staticmethod
    def _candidates(folder: Path) -> list[Path]:
        return [p for p in sorted(folder.iterdir()) if not _ignored(p.name) and p.is_file() and not p.is_symlink()]

    def _check(self, folder: Path, path: Path) -> ValidatedFile | None:
        """Öffnet die Datei zur Probe. ``None``: noch warten, oder sie liegt jetzt in ``fehler``."""
        seen = self._seen[path.name]
        try:
            with path.open("rb") as handle:
                content = handle.read(self._max_bytes + 1)
            stat = path.stat()
        except FileNotFoundError:
            return None
        except PermissionError:
            self._set_aside(folder, path, FAILED_FOLDER, ScanNoticeKind.FAILED, "PaperMind darf die Datei nicht lesen.")
            return None
        if (stat.st_size, stat.st_mtime_ns) != (seen.size, seen.modified):
            return None
        patient = time.monotonic() - seen.since < BROKEN_AFTER_SECONDS
        file: ValidatedFile | None = None
        try:
            file = validate_file(path.name, content, self._max_bytes)
            problem = file_problem(content, file.filename)
        except AppError as error:
            problem = error.detail
        # Halb kopierte PDFs lassen sich manchmal schon öffnen, ihnen fehlt aber das Ende
        cut_off = path.suffix.lower() == ".pdf" and b"%%EOF" not in content[-2048:]
        if patient and (problem or cut_off):
            return None
        if problem:
            self._set_aside(folder, path, FAILED_FOLDER, ScanNoticeKind.FAILED, problem)
            return None
        return file

    # ------------------------------------------------------------------ Annehmen

    async def _take(self, folder: Path, path: Path, file: ValidatedFile) -> None:
        accepted = await asyncio.to_thread(self._intake.accept, file, scan_file=path.name, duplex=self._duplex)
        if accepted.duplicate and await self._handover.forget_deleted(accepted.upload_id):
            accepted = await asyncio.to_thread(self._intake.accept, file, scan_file=path.name, duplex=self._duplex)
        if accepted.duplicate:
            await asyncio.to_thread(
                self._set_aside,
                folder,
                path,
                DONE_FOLDER,
                ScanNoticeKind.KNOWN,
                "Diese Datei ist schon vorhanden.",
                accepted.upload_id,
            )
            return
        logger.info("Scan %s angenommen als Upload %s", path.name, accepted.upload_id)
        await asyncio.to_thread(self._finish_moves, folder)

    def _finish_moves(self, folder: Path) -> None:
        """Verschiebt angenommene Dateien nach ``erledigt``, auch solche von vor einem Neustart."""
        with self._session_factory() as session:
            uploads = UploadRepository(session)
            for upload in uploads.still_in_scan_folder():
                path = folder / (upload.scan_file or "")
                try:
                    # Liegt inzwischen etwas anderes unter dem Namen, ist es eine neue Datei
                    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == upload.checksum:
                        path.rename(_free_path(folder / DONE_FOLDER, path.name))
                except OSError as error:
                    logger.warning("Scan %s bleibt vorerst liegen: %s", path.name, error)
                    continue
                upload.scan_file = None
                uploads.save(upload)

    def _set_aside(
        self, folder: Path, path: Path, target: str, kind: ScanNoticeKind, text: str, upload_id: int | None = None
    ) -> None:
        """Meldung zuerst, dann verschieben: So liegt nie eine Datei ohne Grund in ``fehler``."""
        destination = _free_path(folder / target, path.name)
        with self._session_factory() as session:
            ScanNoticeRepository(session).put(
                filename=path.name, stored_as=destination.name, kind=kind, text=text, upload_id=upload_id
            )
        path.rename(destination)
        logger.info("Scan %s nach %s verschoben: %s", path.name, target, text)

    # ------------------------------------------------------------------- Anzeige

    def overview(self) -> ScanOverview:
        folder = self._folder
        if folder is None:
            return ScanOverview(enabled=False, problem=None, pending=0, notices=[])
        problem = folder_problem(folder)
        if problem:
            return ScanOverview(enabled=True, problem=problem, pending=0, notices=[])
        with self._session_factory() as session:
            uploads = UploadRepository(session)
            notices = []
            for notice in ScanNoticeRepository(session).since(utc_now() - KNOWN_SHOWN_FOR):
                kind = ScanNoticeKind(notice.kind)
                # Hat der Mensch die Datei aus ``fehler`` genommen, ist die Meldung erledigt
                if kind is ScanNoticeKind.FAILED and not (folder / FAILED_FOLDER / notice.stored_as).exists():
                    continue
                upload = uploads.get(notice.upload_id) if notice.upload_id else None
                notices.append(
                    ScanNoticeInfo(
                        id=notice.id,
                        filename=notice.filename,
                        kind=kind,
                        text=notice.text,
                        paperless_doc_id=upload.paperless_doc_id if upload else None,
                        created_at=notice.created_at,
                    )
                )
        return ScanOverview(enabled=True, problem=None, pending=len(self._candidates(folder)), notices=notices)

    def retry(self, notice_id: int) -> None:
        """Legt eine Datei aus ``fehler`` zurück in den Scan-Ordner. Der nächste Durchgang prüft sie neu."""
        with self._session_factory() as session:
            notices = ScanNoticeRepository(session)
            notice = notices.get(notice_id)
            if notice is None or notice.kind != ScanNoticeKind.FAILED.value or self._folder is None:
                raise NotFoundError("Diese Meldung gibt es nicht mehr.")
            path = self._folder / FAILED_FOLDER / notice.stored_as
            if not path.is_file():
                raise NotFoundError(f"„{notice.stored_as}“ liegt nicht mehr im Unterordner „{FAILED_FOLDER}“.")
            path.rename(_free_path(self._folder, notice.filename))
            notices.delete(notice)
