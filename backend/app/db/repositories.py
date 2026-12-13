"""Datenzugriff für Uploads und Aufgaben.

Die Endpunkte sprechen nur mit diesen Klassen und kennen kein SQL. Dadurch lässt
sich das Datenbanksystem später wechseln, ohne die API anzufassen.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.models import DocumentChunk, ReadState, ReadStatus, Task, TaskStatus, Upload, UploadStatus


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

    def list_recent(self, limit: int) -> list[Upload]:
        query = select(Upload).order_by(Upload.created_at.desc(), Upload.id.desc()).limit(limit)
        return list(self._session.scalars(query))

    def save(self, upload: Upload) -> Upload:
        self._session.add(upload)
        self._session.commit()
        return upload

    def count_since(self, since: datetime) -> int:
        query = select(func.count()).select_from(Upload).where(Upload.created_at >= since)
        return self._session.scalar(query) or 0

    def count_open(self) -> int:
        query = (
            select(func.count())
            .select_from(Upload)
            .where(Upload.status == UploadStatus.PROCESSING.value)
        )
        return self._session.scalar(query) or 0


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields) -> Task:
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
        return self._count(
            Task.status == TaskStatus.OPEN.value, Task.due_date.is_not(None), Task.due_date < day
        )

    def count_open_due_between(self, first_day: date, last_day: date) -> int:
        """Offene Aufgaben mit Fälligkeit von ``first_day`` bis einschließlich ``last_day``."""
        return self._count(
            Task.status == TaskStatus.OPEN.value,
            Task.due_date.is_not(None),
            Task.due_date >= first_day,
            Task.due_date <= last_day,
        )

    def _count(self, *conditions) -> int:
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
        sql = (
            "SELECT chunk_fts.rowid FROM chunk_fts JOIN chunks c ON c.id = chunk_fts.rowid "
            "WHERE chunk_fts MATCH :m"
            + (" AND c.upload_id = :u" if upload_id is not None else "")
            + " ORDER BY bm25(chunk_fts) LIMIT :n"
        )
        params: dict = {"m": match, "n": limit}
        if upload_id is not None:
            params["u"] = upload_id
        try:
            return [row[0] for row in self._session.execute(text(sql), params)]
        except OperationalError:
            return []

    def get_many(self, chunk_ids: list[int]) -> dict[int, DocumentChunk]:
        if not chunk_ids:
            return {}
        query = select(DocumentChunk).where(DocumentChunk.id.in_(chunk_ids))
        return {chunk.id: chunk for chunk in self._session.scalars(query)}


class ReadStateRepository:
    """Lesestand je Upload (Tabelle ``lesestand``)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, upload_id: int) -> ReadState | None:
        return self._session.get(ReadState, upload_id)

    def get_many(self, upload_ids: list[int]) -> dict[int, ReadState]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(ReadState).where(ReadState.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def set(self, upload_id: int, status: ReadStatus, **fields) -> ReadState:
        state = self.get(upload_id) or ReadState(upload_id=upload_id)
        state.status = status.value
        for key, value in fields.items():
            setattr(state, key, value)
        self._session.add(state)
        self._session.commit()
        return state

    def unfinished(self) -> list[int]:
        """Uploads, deren Lesen beim letzten Beenden noch wartete oder lief."""
        query = select(ReadState.upload_id).where(
            ReadState.status.in_([ReadStatus.WAITING.value, ReadStatus.READING.value])
        ).order_by(ReadState.upload_id)
        return list(self._session.scalars(query))
