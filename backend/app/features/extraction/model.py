"""Aufruf des Sprachmodells in LM Studio mit festem JSON-Schema."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any, Protocol

import httpx

from app.errors import AppError


class ExtractionUnavailableError(AppError):
    """Das Sprachmodell ist nicht erreichbar."""

    status_code = 503
    code = "extraction_unavailable"


class ExtractionOfflineError(ExtractionUnavailableError):
    """LM Studio ist aus. Das liegt nicht am Dokument, darum lohnt sich ein späterer Versuch."""


class ExtractionInvalidError(AppError):
    """Das Sprachmodell hat eine Antwort geschickt, die nicht zum Schema passt."""

    status_code = 502
    code = "extraction_invalid"


class JsonModel(Protocol):
    model_name: str

    def complete_json(self, system: str, user: str, schema: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        """Antwort des Modells als JSON-Objekt. Fehler: ``ExtractionUnavailableError``/``ExtractionInvalidError``."""


class LmStudioJsonModel:
    def __init__(
        self,
        base_url: str,
        model_name: str,
        timeout: float = 300,
        prepare: Callable[[str], None] | None = None,
    ) -> None:
        self.model_name = model_name
        self._url = f"{base_url.rstrip('/')}/v1/chat/completions"
        self._timeout = timeout
        self._prepare = prepare

    def complete_json(self, system: str, user: str, schema: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        body = {
            "model": self.model_name,
            "temperature": 0,
            "max_tokens": max_tokens,
            "reasoning_effort": "none",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "antwort", "strict": True, "schema": schema},
            },
        }
        if self._prepare is not None:
            self._prepare(self.model_name)
        try:
            response = httpx.post(self._url, json=body, timeout=self._timeout)
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"] or ""
        except (httpx.NetworkError, httpx.ConnectTimeout, httpx.RemoteProtocolError) as error:
            raise ExtractionOfflineError(
                f"LM Studio antwortet nicht. Läuft es mit {self.model_name}? ({type(error).__name__})"
            ) from error
        except httpx.HTTPError as error:
            raise ExtractionUnavailableError(
                f"Das Sprachmodell antwortet nicht. Läuft LM Studio mit {self.model_name}? ({type(error).__name__})"
            ) from error
        except (KeyError, IndexError, ValueError) as error:
            raise ExtractionInvalidError("Das Sprachmodell hat eine unerwartete Antwort geschickt.") from error
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
        try:
            data = json.loads(text)
        except ValueError as error:
            raise ExtractionInvalidError("Die Antwort des Sprachmodells ist kein gültiges JSON.") from error
        if not isinstance(data, dict):
            raise ExtractionInvalidError("Die Antwort des Sprachmodells ist kein JSON-Objekt.")
        return data
