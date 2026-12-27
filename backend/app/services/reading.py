"""Lesen (OCR) eines hochgeladenen Dokuments mit einem Vision-Modell über Docling und LM Studio.

Weg und Einstellungen sind die gemessenen aus ``backend/tools/suche/ocr_lesen.py`` (LightOnOCR-3 0.8B,
Seiten auf 1600 px Höhe, 4 Seiten parallel, etwa 13 s je Seite). ``Reader`` ist die Schnittstelle, die die
Warteschlange kennt. Tests setzen einen unechten Leser ein, damit kein Modell und kein LM Studio nötig ist.

Einschränkungen: Eine vorhandene Textschicht wird nicht genutzt, jedes Dokument wird ganz neu gelesen.
"""

from __future__ import annotations

import io
import logging
import subprocess
import tempfile
import time
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument

logger = logging.getLogger(__name__)

LMS = str(Path.home() / ".lmstudio/bin/lms")
PRESET = "lightonocr3_08b"
PARALLEL = 4
PAGE_HEIGHT = 1600


class Reader(Protocol):
    def read(self, content: bytes, filename: str) -> tuple[DoclingDocument, int]:
        """Liest eine Datei. Gibt das Dokument und die Zahl der Seiten zurück."""


def render_pages(content: bytes, filename: str, target: Path) -> int:
    """Macht aus PDF oder Bild eine PDF mit Seiten von 1600 px Höhe (1 Pixel = 1 Punkt). Gibt die Seitenzahl zurück."""
    from PIL import Image, ImageOps, ImageSequence

    images: list[Image.Image] = []
    # Einschränkung: alle Seiten liegen gleichzeitig im Speicher (etwa 5 MB je Seite)
    if filename.lower().endswith(".pdf"):
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(content)
        for i in range(len(pdf)):
            page = pdf[i]
            images.append(page.render(scale=PAGE_HEIGHT / page.get_height()).to_pil().convert("RGB"))
    else:
        # PNG, JPG und auch mehrseitige TIFF
        with Image.open(io.BytesIO(content)) as image:
            for frame in ImageSequence.Iterator(image):
                frame = ImageOps.exif_transpose(frame)  # Handyfotos liegen sonst gedreht
                if frame.mode in ("RGBA", "LA", "P"):
                    # Transparenz auf Weiß legen, sonst wird der Hintergrund schwarz
                    background = Image.new("RGB", frame.size, "white")
                    background.paste(frame.convert("RGBA"), mask=frame.convert("RGBA").getchannel("A"))
                    frame = background
                images.append(frame.convert("RGB"))
    if not images:
        raise ValueError("Die Datei enthält keine Seite.")
    pages = [
        img
        if img.height == PAGE_HEIGHT
        else img.resize((round(img.width * PAGE_HEIGHT / img.height), PAGE_HEIGHT), Image.Resampling.LANCZOS)
        for img in images
    ]
    pages[0].save(target, save_all=True, append_images=pages[1:], resolution=72)
    return len(pages)


class LmStudioReader:
    """Liest mit dem Vision-Modell ``model`` in LM Studio. Lädt das Modell, falls es nicht geladen ist."""

    def __init__(self, model: str, timeout: float = 900) -> None:
        self.model = model
        self._timeout = timeout

    def _ensure_loaded(self) -> None:
        try:
            loaded = subprocess.run([LMS, "ps"], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError) as error:
            logger.warning("LM Studio-Befehl nicht verfügbar (%s), versuche das Lesen trotzdem.", error)
            return
        if self.model in loaded:
            return
        subprocess.run([LMS, "server", "start"], capture_output=True, timeout=60)
        result = subprocess.run(
            [LMS, "load", self.model, "--context-length", str(16384 * PARALLEL), "--parallel", str(PARALLEL), "-y"],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode:
            raise RuntimeError(f"Lesemodell {self.model} ließ sich nicht laden: {result.stderr[-200:]}")

    def read(self, content: bytes, filename: str) -> tuple[DoclingDocument, int]:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
        from docling.datamodel.settings import settings
        from docling.datamodel.vlm_engine_options import ApiVlmEngineOptions, VlmEngineType
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling.pipeline.vlm_pipeline import VlmPipeline

        self._ensure_loaded()
        with tempfile.TemporaryDirectory(prefix="papermind-lesen-") as folder:
            pdf = Path(folder) / "seiten.pdf"
            pages = render_pages(content, filename, pdf)
            settings.perf.page_batch_size = pages
            options = VlmPipelineOptions(
                enable_remote_services=True,
                vlm_options=VlmConvertOptions.from_preset(
                    PRESET,
                    engine_options=ApiVlmEngineOptions(
                        engine_type=VlmEngineType.API_LMSTUDIO,
                        timeout=self._timeout,
                        concurrency=PARALLEL,
                        params={
                            "model": self.model,
                            "max_tokens": 8000,
                            "temperature": 0.2,
                            "top_p": 0.9,
                            "reasoning_effort": "none",
                        },
                    ),
                ),
            )
            converter = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_cls=VlmPipeline, pipeline_options=options)}
            )
            started = time.perf_counter()
            result = converter.convert(pdf)
            if result.errors:
                logger.warning("Lesen mit Warnungen: %s", [str(e) for e in result.errors][:3])
            logger.info("%s gelesen: %d Seiten in %.0f s", filename, pages, time.perf_counter() - started)
            return result.document, pages
