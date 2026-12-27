"""Datenzugriff für Uploads und Aufgaben.

Die Endpunkte sprechen nur mit diesen Klassen und kennen kein SQL. Dadurch lässt
sich das Datenbanksystem später wechseln, ohne die API anzufassen.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import ColumnElement, delete, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.models import (
    DocumentChunk,
    Extraction,
    ExtractionStatus,
    ReadState,
    ReadStatus,
    Task,
    TaskStatus,
    Upload,
    UploadStatus,
)


class UploadRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, filename: str, chosen_type: str) -> Upload:
        upload = Upload(filename=filename, chosen_type=chosen_type)
        self._session.add(upload)
        self._session.commit()
        return upload

    def get(self, upload_id: int) -> Upload | None:
        return self._session.get(Upload, upload_id)

    def find_by_paperless_id(self, document_id: int) -> Upload | None:
        """Neuester Upload zu einem Paperless-Dokument, abgelehnte Importe ausgenommen."""
        return self._session.scalar(
            select(Upload)
            .where(Upload.paperless_doc_id == document_id, Upload.status != UploadStatus.FAILED.value)
            .order_by(Upload.id.desc())
            .limit(1)
        )

    def create_from_paperless(self, *, filename: str, chosen_type: str, paperless_doc_id: int) -> Upload:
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
        return upload

    def discard_derived(self, upload_id: int, reason: str) -> None:
        """Entfernt, was aus der Datei entstanden ist (Abschnitte, Auswertung), z. B. wenn Paperless den Import ablehnt.

        Sonst stünde ein Dokument in Suche, Chat und Prüfen, das es in Paperless nicht gibt. Der Lesestand bleibt mit
        Begründung stehen, damit die Oberfläche zeigt, warum.
        """
        ChunkRepository(self._session).delete_for_upload(upload_id)
        extraction = self._session.get(Extraction, upload_id)
        if extraction is not None:
            self._session.delete(extraction)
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


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields: Any) -> Task:
        task = Task(**fields)
        self._session.add(task)
        self._session.commit()
        return task

    def get(self, task_id: int) -> Task | None:
        return self._session.get(Task, task_id)

    def list(
        self,
        *,
        status: str | None = None,
        due_before: date | None = None,
        paperless_doc_id: int | None = None,
    ) -> list[Task]:
        """Aufgaben nach Fälligkeit, Aufgaben ohne Datum zuletzt."""
        query = select(Task)
        if status is not None:
            query = query.where(Task.status == status)
        if due_before is not None:
            query = query.where(Task.due_date.is_not(None), Task.due_date < due_before)
        if paperless_doc_id is not None:
            query = query.where(Task.paperless_doc_id == paperless_doc_id)
        query = query.order_by(Task.due_date.is_(None), Task.due_date, Task.id)
        return list(self._session.scalars(query))

    def save(self, task: Task) -> Task:
        self._session.add(task)
        self._session.commit()
        return task

    def delete(self, task: Task) -> None:
        self._session.delete(task)
        self._session.commit()

    def count_done(self) -> int:
        return self._count(Task.status == TaskStatus.DONE.value)

    def count_open(self) -> int:
        return self._count(Task.status == TaskStatus.OPEN.value)

    def count_open_due_before(self, day: date) -> int:
        return self._count(Task.status == TaskStatus.OPEN.value, Task.due_date.is_not(None), Task.due_date < day)

    def count_open_due_between(self, first_day: date, last_day: date) -> int:
        """Offene Aufgaben mit Fälligkeit von ``first_day`` bis einschließlich ``last_day``."""
        return self._count(
            Task.status == TaskStatus.OPEN.value,
            Task.due_date.is_not(None),
            Task.due_date >= first_day,
            Task.due_date <= last_day,
        )

    def _count(self, *conditions: ColumnElement[bool]) -> int:
        query = select(func.count()).select_from(Task).where(*conditions)
        return self._session.scalar(query) or 0


@dataclass
class StoredChunk:
    """Ein Chunk zum Speichern, noch ohne ID."""

    text: str
    embed_text: str
    headings: list[str]
    pages: list[int]
    boxes: dict[int, list[list[float]]]
    is_contact: bool
    embedding: bytes


class ChunkRepository:
    """Chunks und Stichwortindex. Ersetzen je Dokument läuft in einer einzigen Transaktion."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._has_fts = session.get_bind().dialect.name == "sqlite"

    def replace_for_upload(self, upload_id: int, chunks: list[StoredChunk], model_name: str) -> int:
        """Ersetzt alle Chunks eines Dokuments. Schlägt etwas fehl, bleibt der alte Stand."""
        try:
            self._delete(upload_id)
            rows = [
                DocumentChunk(
                    upload_id=upload_id,
                    position=position,
                    text=chunk.text,
                    embed_text=chunk.embed_text,
                    headings_json=json.dumps(chunk.headings, ensure_ascii=False),
                    pages_json=json.dumps(chunk.pages),
                    boxes_json=json.dumps({str(page): boxes for page, boxes in chunk.boxes.items()}),
                    is_contact=chunk.is_contact,
                    embedding=chunk.embedding,
                    embedding_model=model_name,
                )
                for position, chunk in enumerate(chunks)
            ]
            self._session.add_all(rows)
            self._session.flush()  # vergibt die IDs, die der Stichwortindex braucht
            if self._has_fts and rows:  # leere Liste: SQLAlchemy würde sonst einen Fehler werfen
                self._session.execute(
                    text("INSERT INTO chunk_fts(rowid, embed_text) VALUES (:id, :text)"),
                    [{"id": row.id, "text": row.embed_text} for row in rows],
                )
            self._session.commit()
            return len(rows)
        except Exception:
            self._session.rollback()
            raise

    def delete_for_upload(self, upload_id: int) -> None:
        try:
            self._delete(upload_id)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

    def _delete(self, upload_id: int) -> None:
        if self._has_fts:
            self._session.execute(
                text("DELETE FROM chunk_fts WHERE rowid IN (SELECT id FROM chunks WHERE upload_id = :u)"),
                {"u": upload_id},
            )
        self._session.execute(delete(DocumentChunk).where(DocumentChunk.upload_id == upload_id))

    def load_vectors(self, upload_id: int | None = None) -> tuple[list[int], list[bytes]]:
        query = select(DocumentChunk.id, DocumentChunk.embedding).order_by(DocumentChunk.id)
        if upload_id is not None:
            query = query.where(DocumentChunk.upload_id == upload_id)
        rows = self._session.execute(query).all()
        return [row[0] for row in rows], [row[1] for row in rows]

    def keyword_search(self, match: str, limit: int, upload_id: int | None = None) -> list[int]:
        """IDs der besten Treffer im Stichwortindex. Ohne FTS5 (kein SQLite) oder bei ungültiger Anfrage leer."""
        if not self._has_fts or not match:
            return []
        # Nur feste Textbausteine, alle Werte gehen als Parameter hinein
        sql = (
            "SELECT chunk_fts.rowid FROM chunk_fts JOIN chunks c ON c.id = chunk_fts.rowid "
            "WHERE chunk_fts MATCH :m"
            + (" AND c.upload_id = :u" if upload_id is not None else "")
            + " ORDER BY bm25(chunk_fts) LIMIT :n"
        )
        params: dict[str, Any] = {"m": match, "n": limit}
        if upload_id is not None:
            params["u"] = upload_id
        try:
            return [row[0] for row in self._session.execute(text(sql), params)]
        except OperationalError:
            return []

    def for_upload(self, upload_id: int) -> list[DocumentChunk]:
        """Alle Chunks eines Uploads in Lesereihenfolge."""
        query = select(DocumentChunk).where(DocumentChunk.upload_id == upload_id).order_by(DocumentChunk.position)
        return list(self._session.scalars(query))

    def get_many(self, chunk_ids: list[int]) -> dict[int, DocumentChunk]:
        if not chunk_ids:
            return {}
        query = select(DocumentChunk).where(DocumentChunk.id.in_(chunk_ids))
        return {chunk.id: chunk for chunk in self._session.scalars(query)}


class ReadStateRepository:
    """Lesestand je Upload (Tabelle ``lesestand``)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def refreshed(self, upload_id: int) -> ReadState | None:
        """Wie ``get``, aber frisch aus der Datenbank (der Stand wurde in einer anderen Sitzung geändert)."""
        state = self.get(upload_id)
        if state is not None:
            self._session.refresh(state)
        return state

    def get(self, upload_id: int) -> ReadState | None:
        return self._session.get(ReadState, upload_id)

    def get_many(self, upload_ids: list[int]) -> dict[int, ReadState]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(ReadState).where(ReadState.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def set(self, upload_id: int, status: ReadStatus, **fields: Any) -> ReadState:
        state = self.get(upload_id) or ReadState(upload_id=upload_id)
        state.status = status.value
        for key, value in fields.items():
            setattr(state, key, value)
        self._session.add(state)
        self._session.commit()
        return state

    def unfinished(self) -> list[int]:
        """Uploads, deren Lesen beim letzten Beenden noch wartete oder lief."""
        query = (
            select(ReadState.upload_id)
            .where(ReadState.status.in_([ReadStatus.WAITING.value, ReadStatus.READING.value]))
            .order_by(ReadState.upload_id)
        )
        return list(self._session.scalars(query))


class ExtractionRepository:
    """Ergebnis der KI-Extraktion je Upload (Tabelle ``extraktion``)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, upload_id: int) -> Extraction | None:
        return self._session.get(Extraction, upload_id)

    def get_many(self, upload_ids: list[int]) -> dict[int, Extraction]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(Extraction).where(Extraction.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def fail_running(self, error_text: str) -> int:
        """Setzt alle laufenden Auswertungen auf Fehler (nach einem Neustart läuft keine mehr)."""
        rows = list(
            self._session.scalars(select(Extraction).where(Extraction.status == ExtractionStatus.RUNNING.value))
        )
        for row in rows:
            row.status = ExtractionStatus.FAILED.value
            row.error_text = error_text
        self._session.commit()
        return len(rows)

    def list_done(self, limit: int) -> list[Extraction]:
        """Fertige Auswertungen, neueste zuerst."""
        query = (
            select(Extraction)
            .where(Extraction.status == ExtractionStatus.DONE.value)
            .order_by(Extraction.updated_at.desc())
            .limit(limit)
        )
        return list(self._session.scalars(query))

    def set(self, upload_id: int, status: ExtractionStatus, **fields: Any) -> Extraction:
        row = self.get(upload_id) or Extraction(upload_id=upload_id)
        row.status = status.value
        for key, value in fields.items():
            setattr(row, key, value)
        self._session.add(row)
        self._session.commit()
        return row
