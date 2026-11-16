"""Kleiner Zwischenspeicher für Absendernamen aus Paperless.

Paperless liefert bei Dokumenten nur die ID des Absenders. Damit nicht jede
Listenabfrage alle Absender neu lädt, werden die Namen kurz zwischengespeichert.
"""

import time

from app.services.paperless import PaperlessClient

CACHE_SECONDS = 60.0


class CorrespondentLookup:
    def __init__(self, paperless: PaperlessClient) -> None:
        self._paperless = paperless
        self._names_by_id: dict[int, str] = {}
        self._loaded_at: float | None = None

    async def names_for(self, ids: set[int]) -> dict[int, str]:
        """Namen zu den angefragten IDs. Lädt nach, wenn der Speicher alt ist oder eine ID fehlt."""
        if not ids:
            return {}
        expired = self._loaded_at is None or time.monotonic() - self._loaded_at > CACHE_SECONDS
        if expired or not ids <= self._names_by_id.keys():
            entries = await self._paperless.list_correspondents()
            self._names_by_id = {entry["id"]: entry["name"] for entry in entries}
            self._loaded_at = time.monotonic()
        return {key: self._names_by_id[key] for key in ids if key in self._names_by_id}
