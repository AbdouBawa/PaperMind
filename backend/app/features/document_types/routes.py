"""Liste der Dokumenttypen, die der Nutzer beim Hochladen wählen kann."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends

from app.document_types import DEFAULT_DOCUMENT_TYPE
from app.errors import PaperlessError
from app.features.document_types.schemas import DocumentTypeList, DocumentTypeOut
from app.paperless.type_registry import DocumentTypeRegistry
from app.web.deps import get_type_registry

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Dokumenttypen"])


@router.get("/document-types")
async def list_document_types(
    registry: Annotated[DocumentTypeRegistry, Depends(get_type_registry)],
) -> DocumentTypeList:
    """Die Namen stehen fest und kommen auch dann zurück, wenn Paperless gerade fehlt."""
    try:
        await registry.ensure_synced()
    except PaperlessError as error:
        logger.warning("Dokumenttypen nicht abgeglichen: %s", error.detail)
    return DocumentTypeList(
        default_type=DEFAULT_DOCUMENT_TYPE,
        types=[
            DocumentTypeOut(name=name, paperless_id=paperless_id) for name, paperless_id in registry.known_ids().items()
        ],
    )
