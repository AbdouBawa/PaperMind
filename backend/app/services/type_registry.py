"""Zuordnung der PaperMind-Dokumenttypen zu den IDs in Paperless.

Beim Start (und bei Bedarf später) wird geprüft, welche Typen in Paperless
schon existieren. Nur die fehlenden werden angelegt. Mehrfaches Ausführen
ändert deshalb nichts (idempotent).
"""

import asyncio
import logging
from typing import Any

from app.document_types import DOCUMENT_TYPES
from app.errors import PaperlessError, PaperlessUnreachableError, ValidationError
from app.services.paperless import PaperlessClient

logger = logging.getLogger(__name__)


class DocumentTypeRegistry:
    def __init__(self, paperless: PaperlessClient) -> None:
        self._paperless = paperless
        self._ids_by_name: dict[str, int] = {}
        # Alle Typen aus Paperless, auch solche, die nicht von PaperMind stammen
        self._names_by_id: dict[int, str] = {}
        self._lock = asyncio.Lock()

    @property
    def is_synced(self) -> bool:
        return len(self._ids_by_name) == len(DOCUMENT_TYPES)

    async def sync(self) -> list[str]:
        """Gleicht die Typen mit Paperless ab. Gibt die neu angelegten Namen zurück."""
        async with self._lock:
            existing = await self._paperless.list_document_types()
            found = {entry["name"].casefold(): entry for entry in existing}
            created: list[str] = []
            for name in DOCUMENT_TYPES:
                entry = found.get(name.casefold())
                if entry is None:
                    entry = await self._create(name)
                    created.append(name)
                    existing.append(entry)
                self._ids_by_name[name] = entry["id"]
            self._names_by_id = {entry["id"]: entry["name"] for entry in existing}
            if created:
                logger.info("Dokumenttypen in Paperless angelegt: %s", ", ".join(created))
            return created

    async def _create(self, name: str) -> dict[str, Any]:
        try:
            return await self._paperless.create_document_type(name)
        except PaperlessUnreachableError:
            raise
        except PaperlessError:
            # Möglich, wenn der Typ zwischen Abfrage und Anlage woanders entstanden ist
            for entry in await self._paperless.list_document_types():
                if entry["name"].casefold() == name.casefold():
                    return entry
            raise

    async def ensure_synced(self) -> None:
        if not self.is_synced:
            await self.sync()

    async def id_for(self, name: str) -> int:
        """Paperless-ID zu einem PaperMind-Typ."""
        if name not in DOCUMENT_TYPES:
            raise ValidationError(f"Unbekannter Dokumenttyp: {name}")
        await self.ensure_synced()
        return self._ids_by_name[name]

    async def name_for(self, type_id: int | None) -> str | None:
        """Name zu einer Paperless-ID, auch für Typen, die PaperMind nicht verwaltet."""
        if type_id is None:
            return None
        if type_id not in self._names_by_id:
            await self.sync()
        return self._names_by_id.get(type_id)

    def known_ids(self) -> dict[str, int | None]:
        """Alle PaperMind-Typen mit ihrer Paperless-ID (``None``, solange unbekannt)."""
        return {name: self._ids_by_name.get(name) for name in DOCUMENT_TYPES}
