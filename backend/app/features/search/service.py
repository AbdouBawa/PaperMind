"""Suche über die Chunks: Vektorsuche und Stichwortsuche, gemischt per Reciprocal Rank Fusion.

Gemessen mit ``backend/tools/suche/auswertung.py``. Optional ordnet ein Reranker die Kandidaten neu
(``reranking.py``, in der App aus, bis gemessen). Einschränkungen: keine Erkennung von
Fragen ohne Antwort (der Kosinus trennt sie nicht), Stichwortsuche nur auf SQLite (FTS5), alle Vektoren
werden je Anfrage in den Arbeitsspeicher geladen (reicht für wenige tausend Chunks).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from sqlalchemy.orm import Session, sessionmaker

from app.db.repositories.chunks import ChunkRepository, StoredChunk
from app.errors import ModelUnavailableError
from app.features.search.chunking import chunk_document, prepare_document
from app.features.search.embedding import Embedder
from app.features.search.reranking import Reranker

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument

logger = logging.getLogger(__name__)

RRF_K = 60
CANDIDATES = 20

STOPWORDS = frozenset(
    """der die das den dem des ein eine einer eines einem einen und oder auch noch ist sind war wird werden wurde
    ich mir mich mein meine wir uns unser ihr sie es er man was wie wo wann warum wer welche welcher welches
    wieviel viel viele bis ab von vom zu zum zur im in an am auf aus bei mit nach für über unter vor als
    kann darf muss soll gibt gab hat haben habe dann nur nicht kein keine schon mehr""".split()
)


@dataclass
class SearchHit:
    chunk_id: int
    upload_id: int
    text: str
    headings: list[str]
    pages: list[int]
    boxes: dict[int, list[list[float]]]
    is_contact: bool
    score: float


def build_match_query(question: str) -> str:
    """Macht aus einer Frage eine FTS5-Anfrage: Begriffe ohne Stoppwörter, als Präfix, mit OR verbunden.

    Die rohe Frage geht nie an ``MATCH``: Ganze Sätze und Zeichen wie ``?`` oder ``"`` würden sonst
    nichts finden oder einen Syntaxfehler auslösen. ``lower`` statt ``casefold``: ``casefold`` macht aus „ß“
    „ss“, der Stichwortindex behält aber „ß“.
    """
    words = [w.strip(".,?-") for w in re.findall(r"[\wäöüÄÖÜß§./,-]+", question.lower())]
    terms = [f'"{w}"*' for w in words if len(w) >= 2 and w not in STOPWORDS and any(c.isalnum() for c in w)]
    return " OR ".join(terms)


def reciprocal_rank_fusion(*rankings: list[int]) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank + 1)
    return sorted(scores, key=lambda chunk_id: -scores[chunk_id])


class SearchService:
    def __init__(
        self, session_factory: sessionmaker[Session], embedder: Embedder, reranker: Reranker | None = None
    ) -> None:
        self._session_factory = session_factory
        self._embedder = embedder
        self._reranker = reranker

    def index_document(self, upload_id: int, doc: DoclingDocument) -> int:
        """Schneidet ein Dokument, bettet die Chunks ein und ersetzt damit den alten Stand dieses Dokuments."""
        prepare_document(doc)
        chunks = chunk_document(doc, self._embedder.chunk_tokenizer())
        # Erst alles berechnen, dann in einer Transaktion ersetzen: Scheitert das Einbetten, bleibt der alte Stand.
        vectors = self._embedder.embed([c.embed_text for c in chunks]) if chunks else np.zeros((0, 0), np.float32)
        stored = [
            StoredChunk(c.text, c.embed_text, c.headings, c.pages, c.boxes, c.is_contact, vectors[i].tobytes())
            for i, c in enumerate(chunks)
        ]
        with self._session_factory() as session:
            return ChunkRepository(session).replace_for_upload(upload_id, stored, self._embedder.model_name)

    def delete_document(self, upload_id: int) -> None:
        with self._session_factory() as session:
            ChunkRepository(session).delete_for_upload(upload_id)

    def search(
        self, question: str, limit: int = 5, upload_id: int | None = None, *, among: set[int] | None = None
    ) -> list[SearchHit]:
        """Beste Abschnitte zuerst, auf Wunsch nur aus einem Dokument oder aus einer Auswahl (``among``)."""
        question = question.strip()
        if not question:
            return []
        query_vector = self._embedder.embed([question])[0]
        with self._session_factory() as session:
            repo = ChunkRepository(session)
            ids, blobs = repo.load_vectors(upload_id, among=among)
            if not ids:
                return []
            matrix = np.frombuffer(b"".join(blobs), dtype=np.float32).reshape(len(ids), -1)
            order = np.argsort(-(matrix @ query_vector))[:CANDIDATES]
            by_vector = [ids[i] for i in order]
            by_keyword = repo.keyword_search(build_match_query(question), CANDIDATES, upload_id, among=among)
            fused = reciprocal_rank_fusion(by_vector, by_keyword)
            reranked = None
            if self._reranker is not None:
                # Die besten Kandidaten neu ordnen. Eingabe ist derselbe Text wie fürs Embedding (mit Überschriften).
                candidates = fused[:CANDIDATES]
                chunks = repo.get_many(candidates)
                try:
                    reranked = self._reranker.score(question, [chunks[c].embed_text for c in candidates])
                except ModelUnavailableError as error:
                    # Ohne Reranker bleibt die Reihenfolge der gemischten Suche: schlechter, aber kein Ausfall
                    logger.warning("Suche ohne Reranker: %s", error.detail)
            if reranked is not None:
                scores = dict(zip(candidates, reranked, strict=True))
                fused = sorted(candidates, key=lambda c: -scores[c])[:limit]
            else:
                fused = fused[:limit]
                chunks = repo.get_many(fused)
                scores = {
                    chunk_id: sum(
                        1.0 / (RRF_K + ranking.index(chunk_id) + 1)
                        for ranking in (by_vector, by_keyword)
                        if chunk_id in ranking
                    )
                    for chunk_id in fused
                }
            hits = []
            for chunk_id in fused:
                chunk = chunks[chunk_id]
                score = scores[chunk_id]
                hits.append(
                    SearchHit(
                        chunk_id=chunk.id,
                        upload_id=chunk.upload_id,
                        text=chunk.text,
                        headings=json.loads(chunk.headings_json),
                        pages=json.loads(chunk.pages_json),
                        boxes={int(page): boxes for page, boxes in json.loads(chunk.boxes_json).items()},
                        is_contact=chunk.is_contact,
                        score=round(score, 5),
                    )
                )
            return hits
