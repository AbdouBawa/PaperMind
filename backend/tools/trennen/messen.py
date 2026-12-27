"""Wie gut trennt PaperMind einen gescannten Stapel in Dokumente? (F04)

Erfundene Stapel mit bekannter Lösung, darunter mehrseitige Briefe mit und ohne Seitenzahl, Anlagen, zwei Briefe vom selben
Absender und leere Rückseiten. Gezählt wird je Seitenwechsel: richtig, fehlend (zwei Dokumente zusammen), falsch (ein
Dokument zerschnitten), unsicher (geht an den Menschen).

Aufruf (Gemma muss in LM Studio geladen sein):
    backend/.venv/bin/python backend/tools/trennen/messen.py            nur die Entscheidung, aus fertigem Text
    backend/.venv/bin/python backend/tools/trennen/messen.py --lesen    Seiten als Bild erzeugen und wirklich lesen
"""

import argparse
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from PIL import Image, ImageDraw, ImageFont

from app.config import get_settings
from app.features.extraction.model import LmStudioJsonModel
from app.features.reading.reader import LmStudioReader
from app.features.search.chunking import page_texts
from app.features.splitting.detect import find_starts
from app.features.splitting.pages import blank_pages
from tools.trennen.stapel import STAPEL

FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"


@dataclass
class Ergebnis:
    richtig: int = 0
    fehlend: int = 0
    falsch: int = 0
    unsicher: int = 0


def als_pdf(seiten: list[str], ziel: Path) -> None:
    schrift, bilder = ImageFont.truetype(FONT, 28), []
    for text in seiten:
        bild = Image.new("RGB", (1240, 1754), "white")
        ImageDraw.Draw(bild).multiline_text((120, 110), text, font=schrift, fill="black", spacing=12)
        bilder.append(bild)
    bilder[0].save(ziel, save_all=True, append_images=bilder[1:], resolution=150)


def gelesen(seiten: list[str]) -> tuple[list[str], set[int]]:
    settings = get_settings()
    with tempfile.TemporaryDirectory() as ordner:
        pdf = Path(ordner) / "stapel.pdf"
        als_pdf(seiten, pdf)
        dokument, anzahl = LmStudioReader(settings.reader_model).read(pdf.read_bytes(), pdf.name)
        texte = page_texts(dokument, anzahl)
        return texte, blank_pages(pdf.read_bytes(), pdf.name, texte)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lesen", action="store_true")
    lesen = parser.parse_args().lesen
    settings = get_settings()
    model = LmStudioJsonModel(settings.lmstudio_url, settings.extraction_model)
    gesamt = Ergebnis()
    for name, dokumente in STAPEL.items():
        seiten = [seite for dokument in dokumente for seite in dokument]
        anfaenge, nummer = set(), 1
        for dokument in dokumente:
            anfaenge.add(nummer)
            nummer += len(dokument)
        beginn = time.perf_counter()
        texte, leer = gelesen(seiten) if lesen else (seiten, {n for n, s in enumerate(seiten, 1) if not s.strip()})
        lesezeit = time.perf_counter() - beginn
        starts = find_starts(texte, leer, model)
        ergebnis = Ergebnis()
        for start in starts:
            soll = start.page in anfaenge
            if not start.sure:
                ergebnis.unsicher += 1
            elif start.new == soll:
                ergebnis.richtig += 1
            elif soll:
                ergebnis.fehlend += 1
            else:
                ergebnis.falsch += 1
            if not start.sure or start.new != soll:
                print(f"  Seite {start.page}: neu={start.new} sicher={start.sure} soll={soll} | {start.reason}")
        zeit = time.perf_counter() - beginn
        print(
            f"{name}: {len(dokumente)} Dokumente, {len(seiten)} Seiten, {ergebnis}, Lesen {lesezeit:.0f} s, alles {zeit:.0f} s"
        )
        for feld in vars(gesamt):
            setattr(gesamt, feld, getattr(gesamt, feld) + getattr(ergebnis, feld))
    print(f"Zusammen: {gesamt}")


if __name__ == "__main__":
    main()
