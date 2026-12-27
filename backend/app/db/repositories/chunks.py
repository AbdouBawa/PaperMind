"""Datenzugriff für Textabschnitte, Vektoren und Stichwortsuche (FTS5)."""

import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.models import (
    DocumentChunk,
)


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

    def load_vectors(
        self, upload_id: int | None = None, *, among: set[int] | None = None
    ) -> tuple[list[int], list[bytes]]:
        """Alle Vektoren, auf Wunsch nur aus einem Dokument oder aus einer Auswahl (``among``)."""
        query = select(DocumentChunk.id, DocumentChunk.embedding).order_by(DocumentChunk.id)
        if upload_id is not None:
            query = query.where(DocumentChunk.upload_id == upload_id)
        if among is not None:
            query = query.where(DocumentChunk.upload_id.in_(among))
        rows = self._session.execute(query).all()
        return [row[0] for row in rows], [row[1] for row in rows]

    def keyword_search(
        self, match: str, limit: int, upload_id: int | None = None, *, among: set[int] | None = None
    ) -> list[int]:
        """IDs der besten Treffer im Stichwortindex. Ohne FTS5 (kein SQLite) oder bei ungültiger Anfrage leer."""
        if not self._has_fts or not match:
            return []
        # Nur feste Textbausteine, alle Werte gehen als Parameter hinein
        sql = (
            "SELECT chunk_fts.rowid FROM chunk_fts JOIN chunks c ON c.id = chunk_fts.rowid "
            "WHERE chunk_fts MATCH :m"
            + (" AND c.upload_id = :u" if upload_id is not None else "")
            + (" AND c.upload_id IN (SELECT value FROM json_each(:among))" if among is not None else "")
            + " ORDER BY bm25(chunk_fts) LIMIT :n"
        )
        params: dict[str, Any] = {"m": match, "n": limit}
        if upload_id is not None:
            params["u"] = upload_id
        if among is not None:
            params["among"] = json.dumps(sorted(among))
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
