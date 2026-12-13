"""Entfernt die Textschicht aus PDFs: jede Seite wird als Bild gerendert und zu einem Bild-PDF zusammengesetzt.

So misst man nur das Lesen (OCR), nicht den vorhandenen Text. Die Originale bleiben unverändert,
die Kopien landen in einem anderen Ordner.

Aufruf (vom Projektordner aus):
  backend/.venv/bin/python -m backend.tools.messen.ohne_textschicht <Quelle> [<Ziel>] [--dpi 200]
  <Quelle> ist eine PDF-Datei oder ein Ordner mit PDFs. Standardziel: backend/data/messung/ohne_textschicht/
"""

import argparse
from pathlib import Path

import pypdfium2 as pdfium

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "data" / "messung" / "ohne_textschicht"


def strip_text_layer(src: Path, dst: Path, dpi: int = 200) -> int:
    """Schreibt eine Kopie von src ohne Textschicht nach dst. Gibt die Seitenzahl zurück."""
    pdf = pdfium.PdfDocument(str(src))
    images = [page.render(scale=dpi / 72).to_pil().convert("RGB") for page in pdf]
    dst.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(dst, "PDF", resolution=dpi, save_all=True, append_images=images[1:])
    return len(images)


def has_text_layer(path: Path) -> bool:
    pdf = pdfium.PdfDocument(str(path))
    return any(page.get_textpage().count_chars() > 0 for page in pdf)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("quelle", type=Path)
    ap.add_argument("ziel", type=Path, nargs="?", default=DEFAULT_OUT)
    ap.add_argument("--dpi", type=int, default=200)
    a = ap.parse_args()
    files = sorted(a.quelle.glob("*.pdf")) if a.quelle.is_dir() else [a.quelle]
    if a.ziel.resolve() == (a.quelle if a.quelle.is_dir() else a.quelle.parent).resolve():
        raise SystemExit("Ziel darf nicht der Quellordner sein (Originale bleiben unberührt).")
    for f in files:
        out = a.ziel / f.name
        pages = strip_text_layer(f, out, a.dpi)
        print(f"{f.name}: {pages} Seite(n), Textschicht vorher: {has_text_layer(f)}, nachher: {has_text_layer(out)}")


if __name__ == "__main__":
    main()
