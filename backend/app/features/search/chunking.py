"""Aus einem ``DoclingDocument`` die Chunks für die Suche schneiden.

Reine Logik ohne Datenbank und ohne Modell: Der Tokenizer wird übergeben. Docling wird erst
in den Funktionen importiert, damit der Start des Backends schnell bleibt.

Entscheidungen (gemessen mit ``backend/tools/suche/prototyp.py``):
- Bilder werden nicht serialisiert (sonst stehen Kurzbeschreibungen wie „QR code“ in den Chunks).
- Tabellen als Markdown, nicht als Tripel (bessere Treffer, weniger Tokens).
- Ins Embedding geht der Text mit Überschriften-Kette (``embed_text``), angezeigt wird ``text``.
- Chunks entstehen je Dokument und gehen nie über Dokumentgrenzen.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer
    from docling_core.types.doc import DocItem, DoclingDocument

# Heuristik für Behördenbriefe: Zeilen des Kontaktblocks am Seitenende, die das Lesemodell
# nicht als Fußzeile erkannt hat. Für andere Absender greift sie nicht, dann entsteht eben kein Kontakt-Chunk.
FOOTER_PATTERN = re.compile(r"^(Dienstgebäude|Öffnungszeiten|Telefon \+|Bankverbindung|Wir sind auf vielen Wegen)")
CONTACT_HEADING = "Kontakt"


@dataclass
class ChunkData:
    text: str  # wird in der Trefferliste angezeigt
    embed_text: str  # geht ins Embedding und in den Stichwortindex
    headings: list[str]
    pages: list[int]
    # Seite -> Rahmen [links, oben, rechts, unten] als Anteil 0..1, Ursprung oben links
    boxes: dict[int, list[list[float]]] = field(default_factory=dict)
    is_contact: bool = False


def prepare_document(doc: DoclingDocument) -> int:
    """Macht nicht erkannte Fußzeilen zu ``page_footer`` (Hilfsebene). Ändert ``doc``, gibt die Anzahl zurück."""
    from docling_core.types.doc import ContentLayer, DocItemLabel

    changed = 0
    for item in doc.texts:
        if item.label == DocItemLabel.TEXT and FOOTER_PATTERN.match(item.text.strip()):
            item.label = DocItemLabel.PAGE_FOOTER
            item.content_layer = ContentLayer.FURNITURE
            changed += 1
    return changed


def _boxes_of(items: Iterable[DocItem], doc: DoclingDocument) -> dict[int, list[list[float]]]:
    """Rahmen je Seite, normiert auf die Seitengröße des Dokuments, ohne doppelte."""
    found: dict[int, set[tuple[float, float, float, float]]] = {}
    for item in items:
        for prov in item.prov:
            size = doc.pages[prov.page_no].size
            box = prov.bbox.to_top_left_origin(page_height=size.height)
            found.setdefault(prov.page_no, set()).add(
                (
                    round(box.l / size.width, 4),
                    round(box.t / size.height, 4),
                    round(box.r / size.width, 4),
                    round(box.b / size.height, 4),
                )
            )
    return {page: [list(b) for b in sorted(boxes)] for page, boxes in sorted(found.items())}


def chunk_document(doc: DoclingDocument, tokenizer: BaseTokenizer) -> list[ChunkData]:
    """Schneidet ein Dokument in Chunks und hängt einen Kontakt-Chunk aus den Fußzeilen an.

    Die Höchstgröße eines Chunks (Tokens, mit Überschriften) legt der Tokenizer fest
    (``get_max_tokens``, produktiv 512). Tabellen bleiben ganz, solange sie in diese Größe passen,
    sonst werden sie nach Zeilen geteilt und die Kopfzeile wiederholt.
    """
    from docling_core.transforms.chunker.doc_chunk import DocMeta
    from docling_core.transforms.chunker.hierarchical_chunker import (
        ChunkingDocSerializer,
        ChunkingSerializerProvider,
    )
    from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
    from docling_core.transforms.serializer.markdown import MarkdownParams, MarkdownTableSerializer
    from docling_core.types.doc import DocItemLabel

    class _Provider(ChunkingSerializerProvider):
        def get_serializer(self, doc: DoclingDocument) -> ChunkingDocSerializer:
            labels = set(MarkdownParams().labels) - {DocItemLabel.PICTURE}
            return ChunkingDocSerializer(
                doc=doc,
                params=MarkdownParams(labels=labels),
                table_serializer=MarkdownTableSerializer(),
            )

    chunker = HybridChunker(tokenizer=tokenizer, merge_peers=True, serializer_provider=_Provider())
    result: list[ChunkData] = []
    for chunk in chunker.chunk(doc):
        if not chunk.text.strip():
            continue
        meta = cast(DocMeta, chunk.meta)
        boxes = _boxes_of(meta.doc_items, doc)
        result.append(
            ChunkData(
                text=chunk.text,
                embed_text=chunker.contextualize(chunk),
                headings=list(meta.headings or []),
                pages=sorted(boxes),
                boxes=boxes,
            )
        )

    # Ein Kontakt-Chunk je Dokument, damit Fragen nach Adresse oder Telefon einen Treffer haben
    # und derselbe Block bei mehreren Briefen nicht mehrfach die ersten Plätze belegt.
    footers = [
        item
        for item in doc.texts
        if item.label == DocItemLabel.PAGE_FOOTER and item.prov and FOOTER_PATTERN.match(item.text.strip())
    ]
    if footers:
        text = "\n".join(dict.fromkeys(item.text.strip() for item in footers))
        boxes = _boxes_of(footers, doc)
        result.append(
            ChunkData(
                text=text,
                embed_text=f"{CONTACT_HEADING}\n{text}",
                headings=[CONTACT_HEADING],
                pages=sorted(boxes),
                boxes=boxes,
                is_contact=True,
            )
        )
    return result


def page_texts(doc: DoclingDocument, pages: int) -> list[str]:
    """Der gelesene Text je Seite, mit Kopf- und Fußzeilen: Dort steht „Seite 2 von 3“."""
    from docling_core.types.doc import ContentLayer, TableItem, TextItem

    texts: list[list[str]] = [[] for _ in range(pages)]
    for item, _ in doc.iterate_items(included_content_layers=set(ContentLayer)):
        if isinstance(item, TableItem):
            text = item.export_to_markdown(doc)
        elif isinstance(item, TextItem):
            text = item.text
        else:
            continue
        if item.prov and 1 <= item.prov[0].page_no <= pages:
            texts[item.prov[0].page_no - 1].append(text)
    return ["\n".join(lines) for lines in texts]


def load_document(doc_json: str) -> DoclingDocument:
    from docling_core.types.doc import DoclingDocument

    return DoclingDocument.model_validate_json(doc_json)
