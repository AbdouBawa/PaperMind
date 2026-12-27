"""Bausteine für Tests der Suche: ein kleines ``DoclingDocument`` und ein einfacher Tokenizer."""

from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer
from docling_core.types.doc import (
    BoundingBox,
    CoordOrigin,
    DocItemLabel,
    DoclingDocument,
    ProvenanceItem,
    Size,
)
from docling_core.types.doc.document import TableCell, TableData

PAGE_W, PAGE_H = 1000.0, 2000.0


class WordTokenizer(BaseTokenizer):
    """Zählt Wörter als Tokens. Kein Modell nötig."""

    max_tokens: int = 512

    def count_tokens(self, text: str) -> int:
        return len(text.split())

    def get_max_tokens(self) -> int:
        return self.max_tokens

    def get_tokenizer(self):
        return self.count_tokens  # semchunk erwartet eine Zählfunktion


def prov(page: int, left: float, top: float, right: float, bottom: float) -> ProvenanceItem:
    box = BoundingBox(l=left, t=top, r=right, b=bottom, coord_origin=CoordOrigin.TOPLEFT)
    return ProvenanceItem(page_no=page, bbox=box, charspan=(0, 1))


def make_letter(*, heading: str, paragraph: str, with_footer: bool = True, pages: int = 1) -> DoclingDocument:
    """Ein Brief: Überschrift, Absatz, Tabelle, Bild mit Kurzbeschreibung, Kontaktblock als gewöhnlicher Text."""
    doc = DoclingDocument(name="brief")
    for number in range(1, pages + 1):
        doc.add_page(page_no=number, size=Size(width=PAGE_W, height=PAGE_H))
    doc.add_heading(heading, level=1, prov=prov(1, 100, 100, 900, 160))
    doc.add_text(DocItemLabel.TEXT, paragraph, prov=prov(1, 100, 200, 900, 400))
    cells = [
        TableCell(
            text=t,
            start_row_offset_idx=r,
            end_row_offset_idx=r + 1,
            start_col_offset_idx=c,
            end_col_offset_idx=c + 1,
            column_header=(r == 0),
        )
        for r, row in enumerate([["Posten", "Betrag"], ["Regelbedarf", "563,00"]])
        for c, t in enumerate(row)
    ]
    doc.add_table(data=TableData(table_cells=cells, num_rows=2, num_cols=2), prov=prov(1, 100, 450, 900, 600))
    picture = doc.add_picture(prov=prov(1, 100, 650, 300, 750))
    doc.add_text(DocItemLabel.TEXT, "QR code", parent=picture, prov=prov(1, 100, 650, 300, 750))
    if with_footer:
        doc.add_text(DocItemLabel.TEXT, "Öffnungszeiten Montag 08:00 - 12:00", prov=prov(1, 100, 1800, 900, 1850))
    return doc


class FakeReader:
    def __init__(self, error: Exception | None = None, empty: bool = False):
        self.error = error
        self.empty = empty
        self.calls: list[str] = []

    def read(self, content: bytes, filename: str):
        self.calls.append(filename)
        if self.error:
            raise self.error
        if self.empty:
            from docling_core.types.doc import DoclingDocument

            return DoclingDocument(name="leer"), 1
        return make_letter(
            heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen."
        ), 1
