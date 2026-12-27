"""Antwortformat für die wählbaren Dokumenttypen."""

from pydantic import BaseModel


class DocumentTypeOut(BaseModel):
    name: str
    # ``None``, solange Paperless nicht erreichbar war und die ID noch unbekannt ist
    paperless_id: int | None


class DocumentTypeList(BaseModel):
    default_type: str
    types: list[DocumentTypeOut]
