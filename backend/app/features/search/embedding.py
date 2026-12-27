"""Embedding-Modell für die Suche.

``Embedder`` ist die Schnittstelle, die der Suchdienst kennt. Tests setzen einen unechten Embedder ein,
damit kein Modell geladen wird. ``BgeM3Embedder`` lädt BGE-M3 erst bei der ersten Nutzung (rund 3 s und
2,3 GB Arbeitsspeicher), damit der Start des Backends schnell bleibt.
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Protocol

import numpy as np

from app.errors import ModelUnavailableError

if TYPE_CHECKING:
    from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer
    from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"
CHUNK_MAX_TOKENS = 512  # Höchstgröße eines Chunks inklusive Überschriften (gemessen, siehe Plan)


class Embedder(Protocol):
    model_name: str

    def embed(self, texts: list[str]) -> np.ndarray:
        """Normierte Vektoren (Zeilen), float32."""

    def chunk_tokenizer(self) -> BaseTokenizer:
        """Tokenizer für das Chunking. Er muss zum Embedding-Modell passen."""


class BgeM3Embedder:
    model_name = MODEL_NAME

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: SentenceTransformer | None = None
        self._tokenizer: BaseTokenizer | None = None

    def _load(self) -> SentenceTransformer:
        with self._lock:
            if self._model is not None:
                return self._model
            import torch
            from sentence_transformers import SentenceTransformer

            device = "mps" if torch.backends.mps.is_available() else "cpu"
            kwargs = {"torch_dtype": torch.float16} if device == "mps" else {}
            try:
                self._model = SentenceTransformer(MODEL_NAME, device=device, model_kwargs=kwargs)
            except Exception as error:
                raise ModelUnavailableError(
                    f"Das Suchmodell {MODEL_NAME} ließ sich nicht laden. Beim ersten Start lädt es aus dem Internet "
                    f"(etwa 2 GB). ({type(error).__name__})"
                ) from error
            return self._model

    def embed(self, texts: list[str]) -> np.ndarray:
        model = self._model if self._model is not None else self._load()
        with self._lock:  # ein Modell, eine Anfrage nach der anderen
            vectors = model.encode(texts, normalize_embeddings=True, batch_size=16)
        return np.asarray(vectors, dtype=np.float32)

    def chunk_tokenizer(self) -> BaseTokenizer:
        if self._tokenizer is None:
            from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
            from transformers import AutoTokenizer

            self._tokenizer = HuggingFaceTokenizer(
                tokenizer=AutoTokenizer.from_pretrained(MODEL_NAME), max_tokens=CHUNK_MAX_TOKENS
            )
        return self._tokenizer
