"""Teilt mehrseitige Dateien in Dokumente, von selbst oder nach Entscheidung des Menschen (F04).

Eine Datei mit mehreren Seiten geht erst nach Paperless, wenn feststeht, wie viele Dokumente darin sind. Jedes Dokument
wird ein eigener Upload mit eigener PDF. Der gelesene Stapel bleibt gespeichert, darum wird kein Teil zweimal gelesen.
"""

from __future__ import annotations

import io
import json
import logging
import threading
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import PurePath
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app import places
from app.db.models import ExtractionStatus, ReadState, ReadStatus, Stack, Upload, UploadStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import AppError, NotFoundError, ValidationError
from app.features.extraction.model import JsonModel
from app.features.search.chunking import load_document, page_texts
from app.features.splitting.detect import PageStart, find_starts
from app.features.splitting.pages import blank_pages, build_pdf, page_count, page_image, select_pages
from app.inbox import Inbox
from app.paperless.client import PROTECTED_DOCUMENT_IDS

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument

logger = logging.getLogger(__name__)

PAGE_HEIGHT = 1000
# Diese Uploads sind selbst kein Dokument (mehr)
NO_DOCUMENT = {UploadStatus.TO_SPLIT.value, UploadStatus.SPLIT.value, UploadStatus.REPLACED.value}
NOT_READ = "Die Seiten ließen sich nicht lesen."


class SplitConflictError(AppError):
    """Die Datei ist gerade in Arbeit oder schon geteilt."""

    status_code = 409
    code = "split_conflict"


@dataclass(frozen=True)
class StackView:
    upload_id: int
    filename: str
    status: str
    pages: int
    blank: list[int]
    starts: list[PageStart]
    next_id: int | None
    next_filename: str | None


class StackService:
    def __init__(self, session_factory: sessionmaker[Session], inbox: Inbox, model: JsonModel) -> None:
        self._session_factory = session_factory
        self._inbox = inbox
        self._model = model
        # Zwei Klicks auf „Übernehmen“ dürfen nicht zweimal teilen
        self._lock = threading.Lock()
        # Reiht ein neues Dokument zum Lesen und Auswerten ein. Setzt die Lese-Warteschlange
        self.enqueue: Callable[[int], None] = lambda _: None

    # ------------------------------------------------ Für die Lese-Warteschlange

    def saved_reading(self, upload_id: int) -> tuple[DoclingDocument, int] | None:
        """Was schon mit dem Stapel gelesen wurde. Nur beim ersten Mal: „Erneut lesen“ liest wirklich neu."""
        with self._session_factory() as session:
            upload, state = session.get(Upload, upload_id), session.get(ReadState, upload_id)
            if upload is None or (state is not None and state.pages is not None):
                return None
            doc = self._saved_doc(session, upload)
            return None if doc is None else (doc, len(doc.pages))

    def is_one_document(self, upload_id: int, doc: DoclingDocument, pages: int) -> bool:
        """Entscheidet eine frisch gelesene mehrseitige Datei. ``False``: Sie ist geteilt oder wartet auf den Menschen.

        Wirft ``ExtractionOfflineError``, wenn LM Studio aus ist. Das Gelesene ist dann schon gespeichert.
        """
        with self._session_factory() as session:
            upload = session.get(Upload, upload_id)
            if upload is None or upload.status != UploadStatus.SORTING.value:
                # Nach einem Abbruch kann der Stapel schon geteilt sein, als Ganzes darf er dann nicht in die Suche
                return upload is None or upload.status not in NO_DOCUMENT
            stack = session.get(Stack, upload_id) or Stack(upload_id=upload_id)
            stack.pages, stack.doc_json = pages, doc.model_dump_json(exclude_none=True)
            session.add(stack)
            session.commit()
            filename, content = upload.filename, self._content(upload_id)
        texts = page_texts(doc, pages)
        blank = blank_pages(content, filename, texts)
        starts = find_starts(texts, blank, self._model)
        with self._lock, self._session_factory() as session:
            upload, stack = self._require(session, upload_id), session.get_one(Stack, upload_id)
            stack.starts_json = json.dumps([asdict(start) for start in starts], ensure_ascii=False)
            stack.blank_json = json.dumps(sorted(blank))
            if not all(start.sure for start in starts):
                upload.status = UploadStatus.TO_SPLIT.value
                session.commit()
                logger.info("Upload %s: Trennung unsicher, wartet unter „Prüfen“", upload_id)
                return False
            created = self._divide(session, upload, [start.page for start in starts if start.new])
        for child_id in created:
            self.enqueue(child_id)
        return not created

    def ask_human(self, upload_id: int) -> None:
        """Lesen gescheitert: Ohne Text entscheidet der Mensch, sonst käme die Datei nie nach Paperless."""
        with self._session_factory() as session:
            upload = session.get(Upload, upload_id)
            if upload is None or upload.status != UploadStatus.SORTING.value:
                return
            pages = page_count(self._content(upload_id), upload.filename)
            starts = [PageStart(page, new=False, sure=False, reason=NOT_READ) for page in range(2, pages + 1)]
            stack = session.get(Stack, upload_id) or Stack(upload_id=upload_id)
            stack.pages, stack.blank_json = pages, "[]"
            stack.starts_json = json.dumps([asdict(start) for start in starts], ensure_ascii=False)
            session.add(stack)
            upload.status = UploadStatus.TO_SPLIT.value
            session.commit()

    # ------------------------------------------------------------ Für den Menschen

    def waiting(self) -> list[StackView]:
        with self._session_factory() as session:
            return [self._view(session, item) for item in UploadRepository(session).with_status(UploadStatus.TO_SPLIT)]

    def view(self, upload_id: int) -> StackView:
        with self._session_factory() as session:
            return self._view(session, self._require(session, upload_id))

    def page_jpeg(self, upload_id: int, page: int) -> bytes:
        with self._session_factory() as session:
            filename = self._require(session, upload_id).filename
        content = self._content(upload_id)
        if not 1 <= page <= page_count(content, filename):
            raise NotFoundError(f"Seite {page} gibt es nicht.")
        buffer = io.BytesIO()
        page_image(content, filename, page, PAGE_HEIGHT).save(buffer, "JPEG", quality=80)
        return buffer.getvalue()

    def has_file(self, upload_id: int) -> bool:
        return self._inbox.file(upload_id) is not None

    def store(self, upload_id: int, filename: str, content: bytes) -> None:
        self._inbox.store(upload_id, filename, content)

    def split(self, upload_id: int, starts: list[int]) -> list[int]:
        """Teilt vor den Seiten ``starts``. Gibt die entstandenen Dokumente zurück, ungeteilt den Upload selbst."""
        with self._lock, self._session_factory() as session:
            upload = self._require(session, upload_id)
            filed = upload.status == UploadStatus.DONE.value
            if filed:
                self._check_replaceable(session, upload)
            elif upload.status != UploadStatus.TO_SPLIT.value:
                raise SplitConflictError("Diese Datei wartet nicht mehr auf eine Entscheidung.")
            pages = page_count(self._content(upload_id), upload.filename)
            if any(not 1 < start <= pages for start in starts):
                raise ValidationError(f"Trennen geht nur vor den Seiten 2 bis {pages}.")
            if filed and not starts:
                raise ValidationError("Bitte mindestens eine Trennung setzen.")
            created = self._divide(session, upload, starts)
            if not created and filed:
                raise ValidationError("Dort folgen nur leere Seiten, es bliebe bei einem Dokument.")
            if not created:
                # Ein einziges Dokument: Die Datei selbst geht weiter
                upload.status = UploadStatus.UPLOADED.value
                self._read_later(session, upload.id)
                session.commit()
                created = [upload.id]
        for child_id in created:
            self.enqueue(child_id)
        return created

    def merge(self, first_id: int, second_id: int) -> int:
        """Verbindet zwei abgelegte Dokumente zu einem neuen."""
        if first_id == second_id:
            raise ValidationError("Ein Dokument lässt sich nicht mit sich selbst verbinden.")
        with self._lock, self._session_factory() as session:
            both = [self._require(session, upload_id) for upload_id in (first_id, second_id)]
            for upload in both:
                self._check_replaceable(session, upload)
            files = [(self._content(upload.id), upload.filename) for upload in both]
            counts = [page_count(*file) for file in files]
            pdf = build_pdf([(*file, list(range(1, n + 1))) for file, n in zip(files, counts, strict=True)])
            docs = [doc for upload in both if (doc := self._saved_doc(session, upload)) is not None]
            merged = Upload(filename=f"{PurePath(both[0].filename).stem}.pdf", chosen_type=both[0].chosen_type)
            merged.place = places.join([(upload.place, count) for upload, count in zip(both, counts, strict=True)])
            session.add(merged)
            session.flush()
            complete = len(docs) == len(both) and [len(doc.pages) for doc in docs] == counts
            joined = docs[0].concatenate(docs).model_dump_json(exclude_none=True) if complete else None
            session.add(Stack(upload_id=merged.id, pages=sum(counts), doc_json=joined))
            self._inbox.store(merged.id, merged.filename, pdf)
            self._read_later(session, merged.id)
            merged_id = merged.id
            self._replace(session, both)
        self.enqueue(merged_id)
        return merged_id

    def check_replaceable(self, upload_id: int) -> int:
        """Prüft vorab, ob sich ein abgelegtes Dokument ersetzen lässt. Gibt seine Nummer in Paperless zurück."""
        with self._session_factory() as session:
            return self._check_replaceable(session, self._require(session, upload_id))

    # --------------------------------------------------------------------- Intern

    def _divide(self, session: Session, upload: Upload, starts: list[int]) -> list[int]:
        """Legt je Dokument einen Upload an. Leer, wenn alles ein Dokument ist: Dann bleibt die Datei, wie sie ist."""
        content = self._content(upload.id)
        stack = session.get(Stack, upload.id)
        blank = set(json.loads(stack.blank_json)) if stack is not None else set()
        groups = page_groups(page_count(content, upload.filename), starts, blank)
        if len(groups) < 2:
            if upload.status == UploadStatus.SORTING.value:
                upload.status = UploadStatus.UPLOADED.value
                session.commit()
            return []
        stem = PurePath(upload.filename).stem
        files = [build_pdf([(content, upload.filename, pages)]) for pages in groups]
        created = []
        for number, (pages, file) in enumerate(zip(groups, files, strict=True), start=1):
            child = Upload(filename=f"{stem}-{number}.pdf", stack_id=upload.id, stack_pages=json.dumps(pages))
            # Die Seiten nehmen ihre Blätter mit, andere Dokumente verschieben sich nicht
            child.place = places.pick(upload.place, pages)
            session.add(child)
            session.flush()
            self._inbox.store(child.id, child.filename, file)
            self._read_later(session, child.id)
            created.append(child.id)
        if upload.status == UploadStatus.DONE.value:
            self._replace(session, [upload])
        else:
            upload.status = UploadStatus.SPLIT.value
            session.commit()
        logger.info("Upload %s in %d Dokumente geteilt: %s", upload.id, len(created), created)
        return created

    @staticmethod
    def _replace(session: Session, uploads: list[Upload]) -> None:
        """Das alte Dokument gilt nicht mehr: Suche, Chat, Aufgaben und Prüfen zeigen nur noch die neuen."""
        for upload in uploads:
            upload.status = UploadStatus.REPLACED.value
        session.commit()
        for upload in uploads:
            StackService._discard(session, upload.id)

    @staticmethod
    def _discard(session: Session, upload_id: int) -> None:
        UploadRepository(session).discard_derived(upload_id, "")
        ReadStateRepository(session).set(upload_id, ReadStatus.DONE, chunks=0, error_text=None)

    def finish_replacing(self) -> None:
        """Räumt beim Start nach, falls das Backend zwischen „ersetzt“ und dem Aufräumen endete."""
        with self._session_factory() as session:
            for upload in UploadRepository(session).with_status(UploadStatus.REPLACED):
                state = session.get(ReadState, upload.id)
                if state is None or state.status != ReadStatus.DONE.value or state.chunks != 0:
                    self._discard(session, upload.id)

    @staticmethod
    def _read_later(session: Session, upload_id: int) -> None:
        """Gleich mit eintragen: Endet das Backend hier, geht es nach dem Neustart von selbst weiter."""
        state = session.get(ReadState, upload_id) or ReadState(upload_id=upload_id)
        state.status, state.pages, state.error_text = ReadStatus.WAITING.value, None, None
        session.add(state)

    def _check_replaceable(self, session: Session, upload: Upload) -> int:
        if upload.status != UploadStatus.DONE.value or upload.paperless_doc_id is None:
            raise SplitConflictError("Das geht erst, wenn das Dokument fertig abgelegt ist.")
        if upload.paperless_doc_id in PROTECTED_DOCUMENT_IDS:
            raise ValidationError("Die Musterbescheide sind geschützt und lassen sich nicht teilen oder verbinden.")
        state, extraction = session.get(ReadState, upload.id), ExtractionRepository(session).get(upload.id)
        reading = state is not None and state.status in (ReadStatus.WAITING.value, ReadStatus.READING.value)
        if reading or (extraction is not None and extraction.status == ExtractionStatus.RUNNING.value):
            raise SplitConflictError("Das Dokument wird gerade gelesen oder ausgewertet. Bitte kurz warten.")
        return upload.paperless_doc_id

    @staticmethod
    def _saved_doc(session: Session, upload: Upload) -> DoclingDocument | None:
        own = session.get(Stack, upload.id)
        if own is not None and own.doc_json:
            return load_document(own.doc_json)
        parent = session.get(Upload, upload.stack_id) if upload.stack_id else None
        if parent is None or not upload.stack_pages:
            return None
        whole = StackService._saved_doc(session, parent)
        return select_pages(whole, json.loads(upload.stack_pages)) if whole is not None else None

    def _view(self, session: Session, upload: Upload) -> StackView:
        stack = session.get(Stack, upload.id)
        pages = stack.pages if stack is not None else page_count(self._content(upload.id), upload.filename)
        open_starts = json.loads(stack.starts_json) if stack and upload.status == UploadStatus.TO_SPLIT.value else []
        following = session.scalar(
            select(Upload)
            .where(Upload.id > upload.id, Upload.status == UploadStatus.DONE.value)
            .where(Upload.paperless_doc_id.not_in(PROTECTED_DOCUMENT_IDS))
            .order_by(Upload.id)
            .limit(1)
        )
        return StackView(
            upload_id=upload.id,
            filename=upload.filename,
            status=upload.status,
            pages=pages,
            blank=json.loads(stack.blank_json) if stack is not None else [],
            starts=[PageStart(**start) for start in open_starts],
            next_id=following.id if following else None,
            next_filename=following.filename if following else None,
        )

    def _content(self, upload_id: int) -> bytes:
        file = self._inbox.file(upload_id)
        if file is None:
            raise NotFoundError("Die Datei liegt nicht mehr im Eingang.")
        return file.read_bytes()

    @staticmethod
    def _require(session: Session, upload_id: int) -> Upload:
        upload = session.get(Upload, upload_id)
        if upload is None:
            raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
        return upload


def page_groups(pages: int, starts: list[int], blank: set[int]) -> list[list[int]]:
    """Seiten je Dokument. Leere Seiten fallen weg, ein Dokument nur aus leeren Seiten gibt es nicht."""
    edges = [1, *sorted({start for start in starts if 1 < start <= pages}), pages + 1]
    ranges = [range(first, last) for first, last in zip(edges, edges[1:], strict=False)]
    groups = [[page for page in numbers if page not in blank] for numbers in ranges]
    return [group for group in groups if group]
