"""Sorgt vor jeder Anfrage dafür, dass das Sprachmodell mit dem eingestellten Kontext geladen ist.

Ohne das lädt LM Studio das Modell bei der ersten Anfrage selbst, mit 8192 Tokens. Lange Dokumente passen dann nicht.
"""

import logging

from app.features.llm.model_choice import ModelManager, ModelManagerError
from app.features.llm.model_idle import switch_lock

logger = logging.getLogger("papermind")


class ModelReadiness:
    def __init__(self, manager: ModelManager) -> None:
        self._manager = manager

    def __call__(self, name: str) -> None:
        try:
            with switch_lock:
                self._manager.activate(name)
        except ModelManagerError as error:
            # Die Anfrage selbst meldet dem Menschen, was nicht geht
            logger.warning("Sprachmodell nicht vorbereitet: %s", error.detail)
