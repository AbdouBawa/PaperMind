"""Eingaben des Menschen und Werte der KI in eine einheitliche Form bringen."""

import re
from datetime import date

from app.document_types import DOCUMENT_TYPES
from app.errors import ValidationError

MAX_LENGTH = 2000


def clean_sender(raw: str) -> str:
    """„Stadt Musterstadt, Jugendamt, Rathausplatz 1, 12345 Musterstadt“ → „Stadt Musterstadt, Jugendamt“.

    Das Modell liefert den Absender oft mit Anschrift. In Paperless entstünde sonst für jede Schreibweise der Anschrift
    ein eigener Absender. Geschnitten wird am ersten Teil mit einer Ziffer, nie im ersten Teil.
    """
    parts = [part.strip() for part in re.split(r"[,\n;]", raw) if part.strip()]
    kept = parts[:1]
    for part in parts[1:]:
        if re.search(r"\d", part):
            break
        kept.append(part)
    return ", ".join(kept)[:128]


def normalize(kind: str, raw: str) -> str:
    """Prüft eine Eingabe des Menschen. Wirft ``ValidationError`` mit einer Meldung, die sagt, was erwartet wird."""
    value = " ".join(raw.split()) if kind != "worded" else raw.strip()
    if not value or len(value) > MAX_LENGTH:
        raise ValidationError("Bitte einen Wert eingeben.")
    if kind == "type" and value not in DOCUMENT_TYPES:
        raise ValidationError(f"Unbekannter Dokumenttyp: {value}")
    if kind == "date":
        return _date(value)
    if kind == "amount":
        return _amount(value)
    return value


def _date(value: str) -> str:
    german = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", value)
    try:
        if german:
            day, month, year = (int(part) for part in german.groups())
            return date(year, month, day).isoformat()
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValidationError("Bitte ein Datum wie 15.01.2027 eingeben.") from None


def _amount(value: str) -> str:
    text = re.sub(r"\s|€|EUR", "", value, flags=re.IGNORECASE)
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", text):
        text = text.replace(".", "")
    if not re.fullmatch(r"-?\d{1,12}(\.\d{1,2})?", text):
        raise ValidationError("Bitte einen Betrag wie 1.234,56 eingeben.")
    return f"{float(text):.2f}"
