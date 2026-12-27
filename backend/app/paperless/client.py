"""Client für die REST-API von Paperless-ngx.

Dies ist die einzige Stelle im Projekt, die den API-Token kennt und mit Paperless
spricht. Alle anderen Module rufen nur die Methoden dieser Klasse auf.

Geprüft gegen Paperless-ngx 3.4.2 (API-Version 10, siehe ``/api/schema/``).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import httpx

from app.errors import (
    NotFoundError,
    PaperlessAuthError,
    PaperlessError,
    PaperlessServerError,
    PaperlessUnreachableError,
    ProtectedDocumentError,
)

logger = logging.getLogger(__name__)

# Feste API-Version, damit sich Antwortformate bei einem Paperless-Update nicht still ändern
API_VERSION = "10"
PAGE_SIZE = 100
# Für die ganze Dokumentliste: wenige große Seiten statt vieler kleiner Anfragen
DOCUMENT_PAGE_SIZE = 1000
# Musterbescheide: nur lesen. Die Sperre sitzt hier, weil jeder Schreibzugriff durch diese Klasse geht
PROTECTED_DOCUMENT_IDS = frozenset({1, 2, 3, 4})


def _json_object(response: httpx.Response) -> dict[str, Any]:
    """JSON-Objekt aus einer Antwort. Alles andere (Liste, Text) ist ein Fehler von Paperless."""
    data = response.json()
    if not isinstance(data, dict):
        raise PaperlessError("Paperless hat eine unerwartete Antwort geschickt.")
    return data


class PaperlessClient:
    """Dünne, asynchrone Hülle um die benötigten Paperless-Endpunkte."""

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Token {token}",
                "Accept": f"application/json; version={API_VERSION}",
            },
            timeout=timeout,
            transport=transport,
            # Paperless antwortet auf /api/ ohne Schrägstrich mit einer Umleitung
            follow_redirects=True,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    # ------------------------------------------------------------------ Hilfen

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        """Führt eine Anfrage aus und übersetzt Fehler in eigene Ausnahmen."""
        try:
            response = await self._http.request(method, path, **kwargs)
        except httpx.TimeoutException as error:
            raise PaperlessUnreachableError("Paperless hat nicht rechtzeitig geantwortet.") from error
        except httpx.TransportError as error:
            raise PaperlessUnreachableError("Paperless ist nicht erreichbar. Läuft der Dienst?") from error
        self._raise_for_status(response)
        return response

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.is_success:
            return
        status = response.status_code
        if status in (401, 403):
            raise PaperlessAuthError("Paperless lehnt die Anmeldung ab. Bitte den API-Token im Backend prüfen.")
        if status == 404:
            raise NotFoundError("In Paperless nicht gefunden.")
        if status in (502, 503, 504):
            raise PaperlessUnreachableError(f"Paperless ist noch nicht bereit (HTTP {status}).")
        kind = PaperlessServerError if status >= 500 else PaperlessError
        raise kind(f"Paperless meldet einen Fehler (HTTP {status}): {_short_error_text(response)}")

    async def _list_all(
        self, path: str, params: dict[str, Any] | None = None, page_size: int = PAGE_SIZE
    ) -> list[dict[str, Any]]:
        """Liest alle Seiten einer paginierten Liste."""
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            response = await self._request("GET", path, params={**(params or {}), "page": page, "page_size": page_size})
            data = response.json()
            items.extend(data.get("results", []))
            if not data.get("next"):
                return items
            page += 1

    # ------------------------------------------------------------- Erreichbarkeit

    async def ping(self) -> str | None:
        """Prüft Erreichbarkeit und Token. Gibt die Paperless-Version zurück, falls bekannt."""
        response = await self._request("GET", "/api/document_types/", params={"page_size": 1})
        version: str | None = response.headers.get("x-version")
        return version

    # ---------------------------------------------------------------- Stammdaten

    async def list_document_types(self) -> list[dict[str, Any]]:
        return await self._list_all("/api/document_types/")

    async def create_document_type(self, name: str) -> dict[str, Any]:
        return _json_object(await self._request("POST", "/api/document_types/", json={"name": name}))

    async def list_correspondents(self) -> list[dict[str, Any]]:
        return await self._list_all("/api/correspondents/")

    async def create_correspondent(self, name: str) -> dict[str, Any]:
        # 0 = keine automatische Zuordnung: Sonst hängte Paperless den Absender von selbst an andere Dokumente
        body = {"name": name, "matching_algorithm": 0}
        return _json_object(await self._request("POST", "/api/correspondents/", json=body))

    async def list_custom_fields(self) -> list[dict[str, Any]]:
        return await self._list_all("/api/custom_fields/")

    async def create_custom_field(self, name: str, data_type: str) -> dict[str, Any]:
        body = {"name": name, "data_type": data_type}
        return _json_object(await self._request("POST", "/api/custom_fields/", json=body))

    # ------------------------------------------------------------------- Upload

    async def post_document(
        self,
        *,
        filename: str,
        content: bytes,
        mime_type: str,
        title: str | None = None,
        document_type_id: int | None = None,
    ) -> str:
        """Übergibt eine Datei an Paperless. Rückgabe ist die UUID der Importaufgabe."""
        form: dict[str, str] = {}
        if title:
            form["title"] = title
        if document_type_id is not None:
            form["document_type"] = str(document_type_id)
        response = await self._request(
            "POST",
            "/api/documents/post_document/",
            data=form,
            files={"document": (filename, content, mime_type)},
        )
        task_id = response.json()
        if not isinstance(task_id, str) or not task_id:
            raise PaperlessError("Paperless hat keine Aufgaben-ID für den Import geliefert.")
        return task_id

    async def get_task(self, task_id: str) -> dict[str, Any] | None:
        """Liest den Stand einer Importaufgabe. ``None``, solange Paperless sie noch nicht kennt."""
        response = await self._request("GET", "/api/tasks/", params={"task_id": task_id})
        data = response.json()
        # API-Version 10 liefert eine paginierte Liste, ältere Versionen eine reine Liste
        results = data.get("results", []) if isinstance(data, dict) else data
        return results[0] if results else None

    async def import_tasks_since(self, since: datetime) -> list[dict[str, Any]]:
        """Importaufgaben ab einem Zeitpunkt, um eine Übergabe mit unbekanntem Ausgang wiederzufinden."""
        params = {"task_type": "consume_file", "date_created_after": since.isoformat(), "page_size": PAGE_SIZE}
        results = _json_object(await self._request("GET", "/api/tasks/", params=params)).get("results")
        return results if isinstance(results, list) else []

    # ---------------------------------------------------------------- Dokumente

    async def list_documents(self, params: dict[str, Any]) -> dict[str, Any]:
        return _json_object(await self._request("GET", "/api/documents/", params=params))

    async def list_all_documents(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Alle passenden Dokumente. Nach ID geordnet, damit beim Blättern keins fehlt oder doppelt kommt."""
        return await self._list_all("/api/documents/", {**params, "ordering": "id"}, DOCUMENT_PAGE_SIZE)

    async def count_documents(self) -> int:
        data = await self.list_documents({"page_size": 1, "fields": "id"})
        return int(data.get("count", 0))

    async def get_document(self, document_id: int) -> dict[str, Any]:
        return _json_object(await self._request("GET", f"/api/documents/{document_id}/"))

    async def update_document(self, document_id: int, changes: dict[str, Any]) -> dict[str, Any]:
        if document_id in PROTECTED_DOCUMENT_IDS:
            raise ProtectedDocumentError("Dieses Dokument ist ein Musterbescheid und wird in Paperless nicht geändert.")
        return _json_object(await self._request("PATCH", f"/api/documents/{document_id}/", json=changes))

    @asynccontextmanager
    async def stream_document_file(
        self, document_id: int, kind: str, *, original: bool = False
    ) -> AsyncIterator[httpx.Response]:
        """Öffnet Vorschau, Thumbnail oder Download als Datenstrom.

        ``kind`` ist ``preview``, ``thumb`` oder ``download``. Der Strom wird vom
        Backend an den Browser durchgereicht, damit der Token im Backend bleibt.
        """
        if kind not in ("preview", "thumb", "download"):
            raise ValueError(f"Unbekannte Dateiart: {kind}")
        params = {"original": "true"} if original and kind == "download" else None
        request = self._http.build_request("GET", f"/api/documents/{document_id}/{kind}/", params=params)
        try:
            response = await self._http.send(request, stream=True)
        except httpx.TimeoutException as error:
            raise PaperlessUnreachableError("Paperless hat nicht rechtzeitig geantwortet.") from error
        except httpx.TransportError as error:
            raise PaperlessUnreachableError("Paperless ist nicht erreichbar. Läuft der Dienst?") from error
        try:
            if not response.is_success:
                await response.aread()
                self._raise_for_status(response)
            yield response
        finally:
            await response.aclose()


def _short_error_text(response: httpx.Response) -> str:
    """Kürzt die Fehlermeldung von Paperless auf eine anzeigbare Länge."""
    try:
        body = response.json()
    except ValueError:
        body = response.text
    text = str(body).strip() or "keine weitere Angabe"
    return text[:300]
