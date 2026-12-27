"""Absender und eigene Felder in Paperless: Name zu ID, Fehlendes wird angelegt."""

from app.errors import PaperlessError
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry


class PaperlessNames:
    def __init__(self, paperless: PaperlessClient, types: DocumentTypeRegistry) -> None:
        self._paperless = paperless
        self._types = types
        self._custom_fields: dict[str, int] = {}

    async def document_type_id(self, name: str) -> int:
        return await self._types.id_for(name)

    async def correspondent_id(self, name: str) -> int:
        """Groß/Klein zählt nicht: Paperless lehnt denselben Namen in anderer Schreibung ab."""
        name = name[:128]
        for entry in await self._paperless.list_correspondents():
            if entry["name"].casefold() == name.casefold():
                return int(entry["id"])
        return int((await self._paperless.create_correspondent(name))["id"])

    async def custom_field_id(self, name: str, data_type: str) -> int:
        if name not in self._custom_fields:
            found = next((f for f in await self._paperless.list_custom_fields() if f["name"] == name), None)
            found = found or await self._paperless.create_custom_field(name, data_type)
            if found["data_type"] != data_type:
                raise PaperlessError(
                    f"In Paperless gibt es das Feld „{name}“ schon mit anderer Art ({found['data_type']}). "
                    "Bitte dort umbenennen."
                )
            self._custom_fields[name] = int(found["id"])
        return self._custom_fields[name]
