"""Reranker: ordnet die Kandidaten der Suche neu, indem ein Modell Frage und Abschnitt gemeinsam liest.

``Reranker`` ist die Schnittstelle, die der Suchdienst kennt. Tests setzen einen unechten Reranker ein.
``CrossEncoderReranker`` lädt das Modell erst bei der ersten Nutzung. Erprobt (Lizenz Apache 2.0, ohne fremden Code):
``BAAI/bge-reranker-v2-m3`` (568M) und ``Qwen/Qwen3-Reranker-0.6B``. Ob einer die Suche verbessert, misst
``backend/tools/suche/auswertung.py`` (``suchen --reranker``). In der App ist er aus, bis das gemessen ist.
"""

from __future__ import annotations

import threading
from typing import Protocol


class Reranker(Protocol):
    model_name: str

    def score(self, query: str, texts: list[str]) -> list[float]:
        """Ein Wert je Text, höher = passt besser. Die Werte verschiedener Modelle sind nicht vergleichbar."""


class CrossEncoderReranker:
    def __init__(self, model_name: str, max_length: int = 1024) -> None:
        self.model_name = model_name
        self._max_length = max_length
        self._lock = threading.Lock()
        self._model = None

    def _load(self) -> None:
        with self._lock:
            if self._model is not None:
                return
            import torch
            from sentence_transformers import CrossEncoder

            device = "mps" if torch.backends.mps.is_available() else "cpu"
            kwargs = {"torch_dtype": torch.float16} if device == "mps" else {}
            self._model = CrossEncoder(
                self.model_name, device=device, max_length=self._max_length, model_kwargs=kwargs
            )

    def score(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        if self._model is None:
            self._load()
        with self._lock:  # ein Modell, eine Anfrage nach der anderen
            scores = self._model.predict([(query, t) for t in texts], batch_size=8)
        return [float(s) for s in scores]
