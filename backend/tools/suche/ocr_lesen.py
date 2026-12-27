"""Seiten vorbereiten und mit LightOnOCR-3 0.8B über Docling lesen (LM Studio, Seiten parallel, kein Gemma).

Übernommen aus dem privaten Skript ``lauf_dok.py``. Seiten werden auf 1600 px Höhe gebracht und zu einer PDF
mit 1 Pixel = 1 Punkt zusammengesetzt, damit Rahmen und Bild zusammenpassen.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path

LMS = str(Path.home() / ".lmstudio/bin/lms")
LESER = "lightonocr-3-0.8b"
PRESET = "lightonocr3_08b"
PARALLEL = 4
HOEHE = 1600


def vorbereiten(quelle: Path, ziel: Path) -> dict:
    """Kopiert das Original nach ``ziel/original`` und legt ``ziel/seiten/seite_NN.png`` und ``ziel/seiten.pdf`` an.

    ``quelle`` ist eine PDF oder ein Ordner mit ``seite_*.png`` (andere Dateien darin werden nicht kopiert).
    """
    from PIL import Image

    original = ziel / "original"
    seiten = ziel / "seiten"
    if seiten.exists():
        raise SystemExit(f"{ziel} ist schon vorbereitet. Es wird nichts überschrieben.")
    original.mkdir(parents=True)
    seiten.mkdir()
    bilder: list[Image.Image] = []
    if quelle.is_dir():
        pngs = sorted(quelle.glob("seite_*.png"))
        if not pngs:
            raise SystemExit(f"Keine seite_*.png in {quelle}")
        for p in pngs:
            shutil.copy2(p, original / p.name)
            bilder.append(Image.open(p).convert("RGB"))
        art = "fotos"
    else:
        import pypdfium2 as pdfium

        shutil.copy2(quelle, original / quelle.name)
        pdf = pdfium.PdfDocument(str(quelle))
        for i in range(len(pdf)):
            seite = pdf[i]
            bilder.append(seite.render(scale=HOEHE / seite.get_height()).to_pil().convert("RGB"))
        art = "pdf"
    fertig = []
    for nr, img in enumerate(bilder, start=1):
        if img.height != HOEHE:
            img = img.resize((round(img.width * HOEHE / img.height), HOEHE), Image.LANCZOS)
        img.save(seiten / f"seite_{nr:02d}.png")
        fertig.append(img)
    fertig[0].save(ziel / "seiten.pdf", save_all=True, append_images=fertig[1:], resolution=72)
    info = {"seiten": len(fertig), "quelle": art, "original": quelle.name}
    (ziel / "info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    return info


def lesen(auftraege: list[tuple[str, Path, Path]]) -> None:
    """Liest je Auftrag (Name, seiten.pdf, Zielordner) das Dokument und speichert ``dokument.json`` und ``lesen.json``."""
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
    from docling.datamodel.settings import settings
    from docling.datamodel.vlm_engine_options import ApiVlmEngineOptions, VlmEngineType
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.pipeline.vlm_pipeline import VlmPipeline
    import docling

    subprocess.run([LMS, "server", "start"], capture_output=True)
    subprocess.run([LMS, "unload", "--all"], capture_output=True)
    r = subprocess.run(
        [LMS, "load", LESER, "--context-length", str(16384 * PARALLEL), "--parallel", str(PARALLEL), "-y"],
        capture_output=True,
        text=True,
        timeout=600,
    )
    if r.returncode:
        raise SystemExit(f"lms load: {r.stderr[-300:]}")
    try:
        for name, pdf, ziel in auftraege:
            if (ziel / "dokument.json").exists():
                print(f"{name}: schon gelesen, übersprungen", flush=True)
                continue
            ziel.mkdir(parents=True, exist_ok=True)
            from pypdfium2 import PdfDocument

            seitenzahl = len(PdfDocument(str(pdf)))
            settings.perf.page_batch_size = seitenzahl
            opts = VlmPipelineOptions(
                enable_remote_services=True,
                vlm_options=VlmConvertOptions.from_preset(
                    PRESET,
                    engine_options=ApiVlmEngineOptions(
                        engine_type=VlmEngineType.API_LMSTUDIO,
                        timeout=900,
                        concurrency=PARALLEL,
                        params={
                            "model": LESER,
                            "max_tokens": 8000,
                            "temperature": 0.2,
                            "top_p": 0.9,
                            "reasoning_effort": "none",
                        },
                    ),
                ),
            )
            conv = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_cls=VlmPipeline, pipeline_options=opts)}
            )
            t = time.time()
            res = conv.convert(pdf)
            sek = time.time() - t
            doc = res.document
            doc.save_as_json(ziel / "dokument.json")
            info = {
                "leser": LESER,
                "docling": getattr(docling, "__version__", "?"),
                "seiten": seitenzahl,
                "sekunden": round(sek, 1),
                "je_seite": round(sek / seitenzahl, 1),
                "parallel": PARALLEL,
                "status": str(res.status),
                "fehler": [str(e) for e in res.errors][:3],
                "bloecke": dict(Counter(x.label.value for x in doc.texts)),
                "tabellen": len(doc.tables),
                "ohne_position": sum(1 for x in doc.texts if not x.prov),
            }
            (ziel / "lesen.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
            print(
                f"LESEN {name}: {seitenzahl} Seiten in {sek:.0f} s ({sek / seitenzahl:.1f} s je Seite, "
                f"{PARALLEL} parallel), ohne Position {info['ohne_position']}",
                flush=True,
            )
    finally:
        subprocess.run([LMS, "unload", "--all"], capture_output=True)
