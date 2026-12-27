"""Datum und Betrag umrechnen und im gelesenen Text belegen."""

from __future__ import annotations

import re
from datetime import date

from app.features.extraction.text import PageText

MONTHS = {
    "januar": 1,
    "jan": 1,
    "january": 1,
    "februar": 2,
    "feb": 2,
    "february": 2,
    "märz": 3,
    "maerz": 3,
    "mär": 3,
    "mar": 3,
    "march": 3,
    "april": 4,
    "apr": 4,
    "mai": 5,
    "may": 5,
    "juni": 6,
    "jun": 6,
    "june": 6,
    "juli": 7,
    "jul": 7,
    "july": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "oktober": 10,
    "okt": 10,
    "oct": 10,
    "october": 10,
    "november": 11,
    "nov": 11,
    "dezember": 12,
    "dez": 12,
    "dec": 12,
    "december": 12,
}


_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))


DATE_PATTERNS = (
    re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)"),  # 2023-02-08
    re.compile(r"(?<!\d)(\d{1,2})[./](\d{1,2})[./](\d{4}|\d{2})(?!\d)"),  # 08.02.2023, 8.2.23
    re.compile(rf"(?<!\d)(\d{{1,2}})\.?[\s-]*({_MONTH_RE})\.?[\s-]*(\d{{4}})(?!\d)", re.IGNORECASE),  # 8. Februar 2023
)


AMOUNT_RE = re.compile(
    r"(?<![\d.,])\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{1,2})?(?![\d])|(?<![\d.,])\d+(?:[.,]\d{1,2})?(?!\d)"
)


def _make_date(y: int, m: int, d: int) -> date | None:
    if y < 100:
        y += 2000 if y < 70 else 1900
    try:
        return date(y, m, d)
    except ValueError:
        return None


def dates_in(text: str) -> list[date]:
    found: list[date] = []
    for i, pattern in enumerate(DATE_PATTERNS):
        for match in pattern.finditer(text):
            a, b, c = match.groups()
            if i == 0:
                value = _make_date(int(a), int(b), int(c))
            elif i == 1:
                value = _make_date(int(c), int(b), int(a))
            else:
                value = _make_date(int(c), MONTHS[b.lower()], int(a))
            if value:
                found.append(value)
    return found


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    found = dates_in(value)
    return found[0] if found else None


# „14:30“, „10.15 Uhr“, „9 Uhr“. Ein Punkt zählt nur mit „Uhr“ dahinter, sonst wäre „14.30“ auch ein Betrag
TIME_RE = re.compile(r"(?<![\d.,:])([01]?\d|2[0-3])(?::([0-5]\d)(?!\d)|(?:\.([0-5]\d))?\s*uhr\b)", re.IGNORECASE)


def times_in(text: str) -> list[str]:
    """Uhrzeiten als „HH:MM“."""
    return [f"{int(m[1]):02d}:{m[2] or m[3] or '00'}" for m in TIME_RE.finditer(text)]


def parse_time(value: str | None) -> str | None:
    """Wie ``times_in`` für einen einzelnen Wert, hier auch ohne „Uhr“ („9“, „10.15“)."""
    if not value:
        return None
    found = times_in(value) or times_in(f"{value.strip()} Uhr")
    return found[0] if found else None


def parse_amount(value: str | None) -> float | None:
    """'1.644,92 EUR' → 1644.92, '$1,234.50' → 1234.5, '90.39' → 90.39, '1.644' → 1644."""
    if not value:
        return None
    match = re.search(r"\d[\d.,\s]*", str(value))
    if not match:
        return None
    raw = re.sub(r"\s", "", match.group()).rstrip(".,")
    decimal: str | None
    if "," in raw and "." in raw:
        decimal = "," if raw.rfind(",") > raw.rfind(".") else "."
    elif "," in raw:
        decimal = "," if re.search(r",\d{1,2}$", raw) else None
    elif "." in raw:
        decimal = None if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw) else "."
    else:
        decimal = None
    thousands = {",": ".", ".": ",", None: ".,"}[decimal]
    for sep in thousands:
        raw = raw.replace(sep, "")
    if decimal:
        raw = raw.replace(decimal, ".")
    try:
        return float(raw)
    except ValueError:
        return None


def amounts_in(text: str) -> list[float]:
    return [a for m in AMOUNT_RE.finditer(text) if (a := parse_amount(m.group())) is not None]


def _norm(text: str) -> str:
    return re.sub(r"\W+", "", text.lower())


def locate(kind: str, value: str, pages: list[PageText]) -> int | None:
    """Seite, auf der der Wert belegt ist (wörtlich, gleiches Datum oder gleicher Betrag), sonst ``None``."""
    if kind == "date":
        day = parse_date(value)
        return next((p.page for p in pages if day and day in dates_in(p.text)), None)
    if kind == "amount":
        amount = parse_amount(value)
        return next(
            (p.page for p in pages if amount is not None and any(abs(a - amount) < 0.005 for a in amounts_in(p.text))),
            None,
        )
    needle = _norm(value)
    return next((p.page for p in pages if needle and needle in _norm(p.text)), None)
