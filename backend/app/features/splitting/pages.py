"""Seiten einer Datei: leere Seiten, Vorschaubilder, Ausschneiden und Zusammenlegen (F04)."""

from __future__ import annotations

import io
import secrets
from pathlib import PurePath
from typing import TYPE_CHECKING

import pypdfium2 as pdfium
from docling.utils.locks import pypdfium2_lock
from PIL import Image, ImageOps, ImageSequence

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument

# Anteil dunkler Bildpunkte, ab dem eine Seite ohne Text nicht mehr als leer gilt (Lochränder und Staub liegen darunter)
INK_SHARE = 0.002
INK_LEVEL = 160
CHECK_HEIGHT = 600


def select_pages(doc: DoclingDocument, pages: list[int]) -> DoclingDocument:
    """Nur diese Seiten des gelesenen Dokuments, neu ab 1 gezählt."""
    numbers = {old: new for new, old in enumerate(pages, start=1)}
    part = doc.filter(page_nrs=set(pages))
    for item in [*part.texts, *part.tables, *part.pictures, *part.key_value_items, *part.form_items]:
        for origin in item.prov:
            origin.page_no = numbers[origin.page_no]
    part.pages = {numbers[old]: page.model_copy(update={"page_no": numbers[old]}) for old, page in part.pages.items()}
    return part


def blank_pages(content: bytes, filename: str, texts: list[str]) -> set[int]:
    """Seiten ohne Text, die auch im Bild leer sind. Eine Seite nur mit einem Foto ist nicht leer."""
    candidates = [number for number, text in enumerate(texts, start=1) if not text.strip()]
    return {number for number in candidates if _is_blank(page_image(content, filename, number, CHECK_HEIGHT))}


def _is_blank(image: Image.Image) -> bool:
    gray = image.convert("L")
    # Der Rand zählt nicht: Dort liegen Schatten und Lochung
    margin_x, margin_y = gray.width // 20, gray.height // 20
    inner = gray.crop((margin_x, margin_y, gray.width - margin_x, gray.height - margin_y))
    dark = sum(inner.histogram()[:INK_LEVEL])
    return dark / (inner.width * inner.height) < INK_SHARE


def page_count(content: bytes, filename: str) -> int:
    """Zahl der Seiten. Eine Datei, die sich nicht öffnen lässt, zählt als eine: Den Fehler meldet das Lesen."""
    try:
        if _is_pdf(filename):
            with pypdfium2_lock:
                pdf = _open(content)
                pages = len(pdf)
                pdf.close()
                return pages
        with Image.open(io.BytesIO(content)) as image:
            return int(getattr(image, "n_frames", 1))
    except (pdfium.PdfiumError, OSError, ValueError, SyntaxError):
        return 1


def page_image(content: bytes, filename: str, number: int, height: int) -> Image.Image:
    if _is_pdf(filename):
        with pypdfium2_lock:
            pdf = _open(content)
            try:
                page = pdf[number - 1]
                image: Image.Image = page.render(scale=height / page.get_height()).to_pil().convert("RGB")
                return image
            finally:
                pdf.close()
    with Image.open(io.BytesIO(content)) as image:
        image.seek(number - 1)
        frame = ImageOps.exif_transpose(image).convert("RGB")
        return frame.resize((max(round(frame.width * height / frame.height), 1), height))


def build_pdf(parts: list[tuple[bytes, str, list[int]]]) -> bytes:
    """Legt Seiten aus einer oder mehreren Dateien (Inhalt, Name, Seitennummern) in eine neue PDF."""

    sources = [(content if _is_pdf(filename) else _image_to_pdf(content), pages) for content, filename, pages in parts]
    with pypdfium2_lock:
        target = pdfium.PdfDocument.new()
        for content, pages in sources:
            source = _open(content)
            target.import_pages(source, [number - 1 for number in pages])
            source.close()
        buffer = io.BytesIO()
        target.save(buffer)
        target.close()
    # Paperless lehnt gleiche Dateien ab. Wer eine Trennung zurücknimmt, erzeugt aber dieselben Seiten noch einmal
    return buffer.getvalue() + f"\n%PaperMind {secrets.token_hex(8)}\n".encode()


def _image_to_pdf(content: bytes) -> bytes:

    with Image.open(io.BytesIO(content)) as image:
        dpi = image.info.get("dpi", (150, 150))[0] or 150
        frames = [ImageOps.exif_transpose(frame).convert("RGB") for frame in ImageSequence.Iterator(image)]
    buffer = io.BytesIO()
    frames[0].save(buffer, "PDF", save_all=True, append_images=frames[1:], resolution=float(dpi), quality=92)
    return buffer.getvalue()


def _open(content: bytes) -> pdfium.PdfDocument:

    return pdfium.PdfDocument(content)


def _is_pdf(filename: str) -> bool:
    return PurePath(filename).suffix.lower() == ".pdf"
