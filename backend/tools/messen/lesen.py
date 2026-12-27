"""Leseschritt für das Messskript: Weg A (Docling mit Apple Vision) und die Textschicht.

Ergebnisse werden als Dateien abgelegt, damit spätere Schritte nicht neu lesen müssen:
  backend/data/messung/lesen/<satz>/<name>.A.json    DoclingDocument (versioniert durch Docling)
  backend/data/messung/lesen/<satz>/<name>.A.txt     Text aus Docling/OCR (Markdown-frei, nur Export zum Prüfen)
  backend/data/messung/lesen/<satz>/<name>.schicht.txt  Textschicht des PDFs (leer, wenn keine)
  backend/data/messung/lesen/<satz>/<name>.zeit.json    Sekunden
"""

import json
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / "data"
OUT = BASE / "messung" / "lesen"


def _options(*, ocr: bool):
    from docling.datamodel.pipeline_options import OcrMacOptions, OcrMode, PdfPipelineOptions

    opts = PdfPipelineOptions()
    opts.do_ocr = ocr
    if ocr:
        # FULL_PAGE erzwingen: sonst überspringt Docling die OCR, wo das PDF schon Text hat,
        # und wir würden die Textschicht messen statt Apple Vision.
        opts.ocr_options = OcrMacOptions(lang=["en-US", "de-DE"])
        opts.ocr_options.mode = OcrMode.FULL_PAGE
    return opts


def make_converter(*, ocr: bool):
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

    opts = _options(ocr=ocr)
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=opts),
            InputFormat.IMAGE: ImageFormatOption(pipeline_options=opts),
        }
    )


def make_vlm_converter():
    """Weg B: Granite-Docling (258M, MLX) liest die Seitenbilder und liefert DocTags mit Positionen."""
    from docling.datamodel import vlm_model_specs
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import VlmPipelineOptions
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption
    from docling.pipeline.vlm_pipeline import VlmPipeline

    opts = VlmPipelineOptions(vlm_options=vlm_model_specs.GRANITEDOCLING_MLX)
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_cls=VlmPipeline, pipeline_options=opts),
            InputFormat.IMAGE: ImageFormatOption(pipeline_cls=VlmPipeline, pipeline_options=opts),
        }
    )


def page_count(path: Path) -> int:
    if path.suffix.lower() != ".pdf":
        return 1
    from pypdfium2 import PdfDocument  # kommt mit Docling

    return len(PdfDocument(str(path)))


class Reader:
    """Hält die Konverter (laden dauert) und liest Dokumente, jeweils einmal."""

    def __init__(self) -> None:
        self.ocr = make_converter(ocr=True)
        self.layer = make_converter(ocr=False)
        self._warm = False
        self._vlm = None

    def read_b(self, satz: str, path: Path) -> dict:
        """Weg B: Seitenbilder durch Granite-Docling. Weg A muss vorher gelesen sein (Referenztext)."""
        folder = OUT / satz
        zeit_file = folder / f"{path.stem}.zeitB.json"
        if zeit_file.exists():
            return json.loads(zeit_file.read_text())
        if self._vlm is None:
            self._vlm = make_vlm_converter()
            self._vlm.convert(path)  # Modell laden, nicht mitmessen
        t = time.time()
        doc = self._vlm.convert(path).document
        seconds = time.time() - t
        doc.save_as_json(folder / f"{path.stem}.B.json")
        (folder / f"{path.stem}.B.txt").write_text(doc.export_to_text(), encoding="utf-8")
        info = {"sekunden_B": round(seconds, 1)}
        zeit_file.write_text(json.dumps(info))
        return info

    def warm_up(self, sample: Path) -> None:
        """Modelle laden, damit die gemessene Zeit je Dokument ohne Ladezeit ist."""
        if not self._warm:
            self.ocr.convert(sample)
            self._warm = True

    def read(self, satz: str, path: Path) -> dict:
        folder = OUT / satz
        folder.mkdir(parents=True, exist_ok=True)
        name = path.stem
        zeit_file = folder / f"{name}.zeit.json"
        if zeit_file.exists():  # schon gelesen
            return json.loads(zeit_file.read_text())

        t = time.time()
        doc = self.ocr.convert(path).document
        seconds = time.time() - t
        doc.save_as_json(folder / f"{name}.A.json")
        text_a = doc.export_to_text() if hasattr(doc, "export_to_text") else doc.export_to_markdown()
        (folder / f"{name}.A.txt").write_text(text_a, encoding="utf-8")

        layer_text = ""
        if path.suffix.lower() == ".pdf":
            layer_doc = self.layer.convert(path).document
            layer_text = (
                layer_doc.export_to_text() if hasattr(layer_doc, "export_to_text") else layer_doc.export_to_markdown()
            )
        (folder / f"{name}.schicht.txt").write_text(layer_text, encoding="utf-8")

        info = {
            "sekunden_A": round(seconds, 1),
            "seiten": page_count(path),
            "hat_textschicht": len(layer_text.strip()) > 20,
        }
        zeit_file.write_text(json.dumps(info))
        return info


def load_text(satz: str, name: str, kind: str) -> str:
    """kind: 'A', 'B' oder 'schicht'."""
    p = OUT / satz / f"{name}.{kind}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else ""
