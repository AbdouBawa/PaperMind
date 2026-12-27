"""Sprachmodelle in LM Studio: auflisten, laden (mit festem Kontext) und auswerfen.

Nur das Chat-Modell wird gewählt. Das Lese-Modell (``reader_model``), Embedding- und OCR-Modelle
stehen nicht in der Liste.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.errors import AppError


class ModelManagerError(AppError):
    status_code = 503
    code = "model_list_unavailable"


@dataclass(frozen=True)
class ModelInfo:
    name: str
    loaded: bool


class ModelManager(Protocol):
    def list_models(self) -> list[ModelInfo]: ...

    def start(self) -> None:
        """Startet LM Studio auf diesem Rechner, falls es nicht läuft."""

    def activate(self, name: str) -> None:
        """Macht ``name`` zum geladenen Chat-Modell mit dem eingestellten Kontext und wirft dafür andere aus."""

    def eject(self) -> None:
        """Wirft Chat- und Lese-Modell aus dem Speicher."""


def _is_chat_model(entry: dict[str, Any], reader: str) -> bool:
    key = entry.get("key", "")
    return entry.get("type") == "llm" and key != reader and "ocr" not in key.lower()


class LmStudioModels:
    def __init__(
        self,
        base_url: str,
        reader_model: str,
        context_length: int,
        load_timeout: float = 600,
        start_server: Callable[[], None] | None = None,
    ) -> None:
        self._base = f"{base_url.rstrip('/')}/api/v1/models"
        self._reader = reader_model
        self._context = context_length
        self._load_timeout = load_timeout
        self._start_server = start_server

    def _entries(self) -> list[dict[str, Any]]:
        try:
            response = httpx.get(self._base, timeout=5)
            response.raise_for_status()
            entries: list[dict[str, Any]] = response.json()["models"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise ModelManagerError("Die Modellliste ist nicht abrufbar. Läuft LM Studio?") from error
        return entries

    def list_models(self) -> list[ModelInfo]:
        try:
            return [
                ModelInfo(entry["key"], bool(entry.get("loaded_instances")))
                for entry in self._entries()
                if _is_chat_model(entry, self._reader)
            ]
        except (KeyError, TypeError, AttributeError) as error:
            raise ModelManagerError("LM Studio hat eine unerwartete Modellliste geschickt.") from error

    def start(self) -> None:
        if self._start_server is not None:
            self._start_server()
        try:
            self._entries()
        except ModelManagerError as error:
            raise ModelManagerError(
                "LM Studio ließ sich nicht starten. Bitte das Programm selbst öffnen und den Server einschalten."
            ) from error

    def _post(self, action: str, body: dict[str, Any], timeout: float, error_text: str) -> None:
        try:
            httpx.post(f"{self._base}/{action}", json=body, timeout=timeout).raise_for_status()
        except httpx.HTTPError as error:
            raise ModelManagerError(error_text) from error

    def _unload(self, entries: list[dict[str, Any]]) -> None:
        for entry in entries:
            for instance in entry.get("loaded_instances") or []:
                try:
                    instance_id = instance["id"]
                except (KeyError, TypeError) as error:
                    raise ModelManagerError("LM Studio hat eine unerwartete Modellliste geschickt.") from error
                self._post(
                    "unload",
                    {"instance_id": instance_id},
                    30,
                    f"{entry.get('key')} ließ sich nicht auswerfen. Bitte in LM Studio auswerfen.",
                )

    def _has_enough_context(self, entry: dict[str, Any]) -> bool:
        """LM Studio lädt ein Modell bei einer Anfrage auch von selbst, dann mit seinem kleinen Standard-Kontext."""
        try:
            wanted = min(self._context, entry.get("max_context_length") or self._context)
            return all(i["config"]["context_length"] >= wanted for i in entry["loaded_instances"])
        except (KeyError, TypeError):
            return True  # Ohne die Angabe lieber nicht neu laden

    def activate(self, name: str) -> None:
        entries = self._entries()
        target = next((e for e in entries if e.get("key") == name), None)
        if target is None:
            raise ModelManagerError(f"{name} ist in LM Studio nicht vorhanden.")
        if target.get("loaded_instances") and self._has_enough_context(target):
            return
        # Zuerst das bisherige Chat-Modell auswerfen, zwei große Modelle passen nicht in den Speicher
        self._unload([e for e in entries if _is_chat_model(e, self._reader)])
        self._post(
            "load",
            {"model": name, "context_length": self._context},
            self._load_timeout,
            f"{name} ließ sich nicht laden, es ist jetzt kein Chat-Modell geladen. "
            "Bitte erneut versuchen oder in LM Studio prüfen (Speicher frei?).",
        )

    def eject(self) -> None:
        self._unload([e for e in self._entries() if _is_chat_model(e, self._reader) or e.get("key") == self._reader])
