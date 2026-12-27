"""Prüffunktionen für das Messskript (reine Funktionen, ohne KI und ohne Dateien).

Begriffe:
- „Zitat gefunden“: Das wörtliche Zitat des Modells steht im Referenztext (OCR oder Textschicht).
- „unsicher“: Das Zitat fehlt oder steht nicht im Referenztext. Ein Mensch müsste das Feld prüfen.
- „erfunden“: Der Wert ist laut Musterlösung falsch UND steht nicht im Referenztext.
"""

import re
import unicodedata
from difflib import SequenceMatcher


def normalize(text: str) -> str:
    """Kleinbuchstaben, ohne Akzente, Leerraum zusammengefasst, Satzzeichen an den Rändern weg."""
    text = unicodedata.normalize("NFKD", str(text))
    text = text.translate(
        str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})
    )
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    return re.sub(r"\s+", " ", text).strip(" \t\n.,;:")


def _squash(text: str) -> str:
    """Nur Buchstaben und Ziffern, damit OCR-Leerzeichen und Zeilenumbrüche nicht stören."""
    return re.sub(r"[^0-9a-z]", "", normalize(text))


def quote_in_text(quote: str, text: str) -> bool:
    """Steht das Zitat (ohne Rücksicht auf Leerraum und Groß-/Kleinschreibung) im Text?"""
    q = _squash(quote)
    return bool(q) and q in _squash(text)


def value_in_text(value: str, text: str) -> bool:
    """Wie quote_in_text, für einen einzelnen Wert (Name, Betrag, Datum)."""
    return quote_in_text(value, text)


def amount_variants(amount: float) -> list[str]:
    """Schreibweisen eines Betrags, wie sie im Text stehen könnten (10, 10.00, 1,234.50, 1234,50)."""
    cents = f"{amount:.2f}"
    whole = f"{amount:.0f}" if float(amount).is_integer() else cents
    grouped = f"{amount:,.2f}"
    return list(
        {cents, whole, grouped, cents.replace(".", ","), grouped.replace(",", "X").replace(".", ",").replace("X", ".")}
    )


def amount_in_text(amount: float, text: str) -> bool:
    """Kommt der Betrag in irgendeiner üblichen Schreibweise im Text vor?"""
    flat = re.sub(r"\s+", "", text)
    return any(v in flat for v in amount_variants(amount))


def values_match(predicted: str, gold: str) -> bool:
    """Gleicher Wert nach Normalisierung. Zahlen werden als Zahl verglichen (10 = 10.00)."""
    p, g = normalize(predicted), normalize(gold)
    if p == g:
        return True
    try:
        return abs(float(p.replace(",", "")) - float(g.replace(",", ""))) < 0.005
    except ValueError:
        return False


def contains_match(predicted: str, gold: str) -> bool:
    """Für FATURA: Die Musterlösung enthält Beschriftungen („Buyer :Johnny Pope“), darum Enthaltensein."""
    p, g = _squash(predicted), _squash(gold)
    return bool(p) and bool(g) and (p in g or g in p)


def classify_field(predicted: str, quote: str, gold: str, reference_text: str, *, match=values_match) -> str:
    """Bewertet ein Feld. Rückgabe: 'richtig', 'leer', 'unsicher', 'falsch' oder 'erfunden'.

    'richtig'  : Wert stimmt mit der Musterlösung überein.
    'unsicher' : Wert stimmt nicht, aber das Zitat fehlt oder steht nicht im Text
                 (der Mensch hätte es in „Prüfen“ gesehen) und der Wert steht trotzdem im Text.
    'erfunden' : Wert stimmt nicht und steht nirgends im Referenztext.
    'falsch'   : Wert stimmt nicht, steht aber im Text (falsche Stelle gelesen).
    """
    if match(predicted, gold):
        return "richtig"
    if normalize(predicted) in ("", "leer"):
        return "leer"  # Modell verzichtet: nicht erfunden, aber auch nicht gefunden
    if not value_in_text(predicted, reference_text):
        return "erfunden"
    return "unsicher" if not quote_in_text(quote, reference_text) else "falsch"


def flagged_uncertain(predicted: str, quote: str, reference_text: str) -> bool:
    """Würde das Feld in „Prüfen“ landen? Ja, wenn das Zitat fehlt oder nicht im Text steht."""
    return not quote_in_text(quote, reference_text) or not value_in_text(predicted, reference_text)


def text_similarity(a: str, b: str) -> float:
    """Ähnlichkeit zweier Texte von 0 bis 1 (für Real5, nur Leseschritt)."""
    return SequenceMatcher(None, normalize(a), normalize(b), autojunk=False).ratio()


def values_missing_in_reference(text_b: str, reference_a: str) -> list[str]:
    """Weg-B-Kontrolle: Beträge und Datumsangaben im Text von Weg B, die in Weg A / Textschicht fehlen."""
    pattern = r"\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d[\d.,]*\d"
    flat_ref = re.sub(r"\s+", "", reference_a)
    return sorted({m for m in re.findall(pattern, text_b) if len(m) >= 3 and m.replace(" ", "") not in flat_ref})
