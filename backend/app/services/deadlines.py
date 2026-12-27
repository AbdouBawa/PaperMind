"""Relative Fristen im Code berechnen, statt das Sprachmodell rechnen zu lassen.

Übernommen aus dem früheren Versuch (``LokaleKI/tests/fristen.py``): Dort lagen die Fehler des Modells fast nur bei
selbst errechneten Fristen. Das Modell liefert die Regel wörtlich, der Code rechnet.

Unterstützt Regeln wie „innerhalb eines Monats nach Bekanntgabe“, „2 Wochen nach Zugang“, „14 Tage nach Erhalt“.
Bekanntgabe per Post (Bekanntgabefiktion, z. B. § 37 Abs. 2 SGB X): am 3. Tag nach dem Datum des Bescheids,
ab 2025 am 4. Tag. Fällt das Ende auf Samstag oder Sonntag, gilt der nächste Montag.
Regeln mit anderem Bezug („3 Monate vor Vertragsende“, „zum Quartalsende“) rechnet der Code nicht, sie bleiben ohne Datum.
Grenzen: Feiertage werden nicht berücksichtigt. Das Ergebnis ist ein Richtwert, keine Rechtsberatung.
"""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

NUMBER_WORDS = {
    "ein": 1,
    "eine": 1,
    "einen": 1,
    "eines": 1,
    "einem": 1,
    "zwei": 2,
    "drei": 3,
    "vier": 4,
    "sechs": 6,
    "zwölf": 12,
    "vierzehn": 14,
}
RULE_RE = re.compile(r"(\d+|ein\w*|zwei|drei|vier|sechs|zwölf|vierzehn)\s+(monat|woche|tag)", re.IGNORECASE)
NEW_NOTICE_RULE = date(2025, 1, 1)  # ab hier 4 statt 3 Tage bis zur Bekanntgabe
# Regeln, die nicht „ab dem Schreiben vorwärts“ gemeint sind (z. B. „3 Monate vor Vertragsende“, „zum Quartalsende“):
# Hier würde Vorwärtsrechnen ein falsches Datum ergeben, also lieber kein Datum. Nur „vor“ direkt hinter der Frist
# zählt: „Klage vor dem Sozialgericht“ in einer normalen Regel bleibt berechenbar.
NOT_FORWARD_RE = re.compile(
    r"(monat|woche|tag)\w*\s+(vor|vorher)\b|\bzum (ende|schluss|ablauf)\b|quartal", re.IGNORECASE
)


def add_months(day: date, months: int) -> date:
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def compute_deadline(rule: str, reference: date) -> tuple[date | None, str]:
    """Fristende aus Regel und Bezugsdatum (meist Datum des Schreibens). Gibt (Datum oder None, Erklärung)."""
    text = rule.lower()
    if NOT_FORWARD_RE.search(text):
        return None, "Regel nicht berechnet (Bezug ist nicht das Datum des Schreibens)"
    match = RULE_RE.search(text)
    if not match:
        return None, "Regel nicht erkannt"
    amount = int(match.group(1)) if match.group(1).isdigit() else NUMBER_WORDS.get(match.group(1), 1)
    unit = match.group(2)

    start, explanation = reference, f"ab {reference:%d.%m.%Y}"
    if "bekanntgabe" in text:
        days = 4 if reference >= NEW_NOTICE_RULE else 3
        start = reference + timedelta(days=days)
        explanation = f"Bekanntgabe {start:%d.%m.%Y} ({days} Tage nach dem Schreiben)"

    if unit == "monat":
        end = add_months(start, amount)
    elif unit == "woche":
        end = start + timedelta(weeks=amount)
    else:
        end = start + timedelta(days=amount)
    while end.weekday() >= 5:
        end += timedelta(days=1)
    unit_word = {"monat": "Monat(e)", "woche": "Woche(n)", "tag": "Tag(e)"}[unit]
    return end, f"{explanation} + {amount} {unit_word}, Wochenende verschoben, ohne Feiertage"
