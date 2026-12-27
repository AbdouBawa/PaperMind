"""KI-Extraktion: Dokumenttyp und wichtige Felder aus dem gelesenen Text (Meilenstein 2).

Ablauf je Dokument (zwei Aufrufe an ein lokales Sprachmodell in LM Studio, jeweils mit festem JSON-Schema):
1. Typ: eine der festen Kategorien aus ``document_types.py``.
2. Felder: Grundfelder für alle Typen plus eine kleine Feldgruppe je Typfamilie (Rechnung, Bescheid, Vertrag).

Das Modell liefert die Werte so, wie sie im Text stehen. Alles Weitere macht der Code:
- Datum und Betrag werden im Code umgerechnet (das Modell las im Test „1.644,92“ als 1,644).
- ``konfidenz`` ist **keine Wahrscheinlichkeit**, sondern eine feste Regel: Wert steht wörtlich (bzw. als gleiches Datum
  oder gleicher Betrag) im gelesenen Text → 0,95 („sicher“), steht nicht drin → 0,5 („unsicher“), leer → 0 („fehlt“).
  Vom Modell formulierte Felder (Titel, Zusammenfassung) bekommen 0,7.
  Die Selbsteinschätzung des Modells wird nicht genutzt.
- ``quelle`` ist die Seite, auf der der Wert gefunden wurde.
- Ungültige Antworten (kein JSON, unbekannter Typ) gelten als Fehler und werden nicht still repariert.
Fristen: feste Daten werden übernommen, relative Regeln rechnet ``deadlines.compute_deadline`` ab dem Dokumentdatum aus
(Richtwert, höchstens „unsicher“ bis „formuliert“, nie „sicher“).
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from app.document_types import DOCUMENT_TYPES
from app.features.extraction.deadlines import compute_deadline
from app.features.extraction.fields import (
    APPOINTMENTS_SYSTEM,
    APPOINTMENTS_USER,
    FIELDS_SYSTEM,
    FIELDS_USER,
    TYPE_SYSTEM,
    TYPE_USER,
    FieldSpec,
    appointments_schema,
    fields_for,
    fields_schema,
    type_schema,
)
from app.features.extraction.model import ExtractionInvalidError, JsonModel
from app.features.extraction.text import PageText, prompt_text
from app.features.extraction.values import locate, parse_amount, parse_date, parse_time, times_in

logger = logging.getLogger(__name__)

# Obergrenze für den Text im Prompt (Zeichen). Längere Dokumente werden gekürzt, das wird im Ergebnis vermerkt.
DEFAULT_MAX_CHARS = 36000


# Für den Typ reicht der Anfang
TYPE_INPUT_CHARS = 4000


SAFE, UNSURE, WORDED, MISSING = 0.95, 0.5, 0.7, 0.0


@dataclass
class ExtractedField:
    key: str
    label: str
    wert: str | None
    konfidenz: float
    quelle: str | None
    roh: str | None = None  # Wert so, wie das Modell ihn schrieb


@dataclass
class ExtractedDeadline:
    beschreibung: str
    art: str
    faellig_am: str | None  # ISO-Datum: fest aus dem Text oder bei relativer Regel vom Code berechnet
    regel: str | None
    quelle: str | None
    konfidenz: float
    # Bei relativer Frist: wie der Code gerechnet hat (Richtwert, ohne Feiertage)
    berechnung: str | None = None


@dataclass
class ExtractedAppointment:
    titel: str
    tag: str  # ISO-Datum
    beginn: str | None  # „HH:MM“, ohne Uhrzeit ist der Termin ganztägig
    ende: str | None
    ort: str | None
    quelle: str | None
    konfidenz: float


@dataclass
class ExtractionResult:
    doc_type: str
    fields: list[ExtractedField]
    deadlines: list[ExtractedDeadline]
    amounts: list[dict[str, Any]]
    truncated: bool
    seconds: float
    model_name: str
    # ``None``: Die Antwort zu den Terminen war nicht lesbar
    appointments: list[ExtractedAppointment] | None = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def _page_label(page: int | None) -> str | None:
    return f"Seite {page}" if page else ("im Text" if page == 0 else None)


def build_field(spec: FieldSpec, raw_value: object, pages: list[PageText]) -> ExtractedField:
    raw = str(raw_value).strip() if raw_value not in (None, "") else None
    if raw is None or raw.lower() in {"null", "leer", "none", "-"}:
        return ExtractedField(spec.key, spec.label, None, MISSING, None)
    if spec.kind == "worded":
        return ExtractedField(spec.key, spec.label, raw, WORDED, "von der KI formuliert", raw)
    value = raw
    if spec.kind == "date" and (parsed := parse_date(raw)):
        value = parsed.isoformat()
    elif spec.kind == "amount" and (amount := parse_amount(raw)) is not None:
        value = f"{amount:.2f}"
    page = locate(spec.kind, raw, pages)
    return ExtractedField(spec.key, spec.label, value, SAFE if page is not None else UNSURE, _page_label(page), raw)


def build_deadline(item: dict[str, Any], pages: list[PageText], reference: date | None = None) -> ExtractedDeadline:
    """Frist übernehmen. Relative Regeln rechnet der Code ab ``reference`` (Datum des Schreibens) aus."""
    art = str(item.get("art"))
    if art not in {"festes_datum", "relativ", "ohne_datum"}:
        art = "ohne_datum"
    raw_date = item.get("datum") or None
    parsed = parse_date(raw_date) if art == "festes_datum" else None
    # „15.01.“ ohne Jahr: kein Fälligkeitstag, aber der Mensch soll sehen, was da steht
    rule = item.get("regel") or (raw_date if art == "festes_datum" and parsed is None else None)
    if parsed and raw_date:
        page = locate("date", raw_date, pages)
    elif rule:
        page = locate("text", rule, pages)
    else:
        page = None
    due, explanation, confidence = parsed, None, SAFE if page is not None else UNSURE
    if art == "relativ" and rule:
        if reference is None:
            explanation = "Nicht berechnet: Datum des Schreibens fehlt"
        else:
            due, explanation = compute_deadline(rule, reference)
        # Berechnete Fristen sind Richtwerte: nie „sicher“, der Mensch prüft
        confidence = min(confidence, WORDED) if due else UNSURE
    return ExtractedDeadline(
        beschreibung=str(item.get("beschreibung") or "").strip(),
        art=art,
        faellig_am=due.isoformat() if due else None,
        regel=rule,
        quelle=_page_label(page),
        konfidenz=confidence,
        berechnung=explanation,
    )


def build_appointment(item: dict[str, Any], pages: list[PageText]) -> ExtractedAppointment | None:
    """Termin übernehmen. Ohne lesbaren Tag gehört er in keinen Kalender.

    Sicher ist er nur, wenn Tag und Uhrzeit im Text stehen.
    """
    day = parse_date(item.get("datum"))
    title = str(item.get("titel") or "").strip()
    if day is None or not title:
        return None
    start, end = parse_time(item.get("beginn")), parse_time(item.get("ende"))
    page = locate("date", str(item.get("datum")), pages)
    times = {time for entry in pages for time in times_in(entry.text)}
    # „von 9 bis 15 Uhr“: Nur hinter der zweiten Zahl steht „Uhr“
    proven = page is not None and (start is None or start in times or end in times)
    return ExtractedAppointment(
        titel=title,
        tag=day.isoformat(),
        beginn=start,
        ende=end if start and end and end > start else None,
        ort=str(item.get("ort") or "").strip() or None,
        quelle=_page_label(page),
        konfidenz=SAFE if proven else UNSURE,
    )


def _items(data: dict[str, Any], key: str, limit: int) -> list[dict[str, Any]]:
    return [item for item in (data.get(key) or [])[:limit] if isinstance(item, dict)]


def find_appointments(text: str, pages: list[PageText], model: JsonModel) -> list[ExtractedAppointment] | None:
    """Fragt nur nach Terminen, wenn überhaupt eine Uhrzeit im Text steht: Die meisten Briefe kostet das keine Zeit.

    ``None``: Die Antwort war nicht lesbar. Das heißt nicht „keine Termine“, schon eingetragene bleiben stehen.
    """
    if not times_in(text):
        return []
    try:
        answer = model.complete_json(
            APPOINTMENTS_SYSTEM, APPOINTMENTS_USER.format(text=text), appointments_schema(), 600
        )
    except ExtractionInvalidError:
        # Typ, Felder und Fristen sind schon da und sollen daran nicht scheitern
        logger.warning("Termine nicht lesbar, Auswertung ohne Termine")
        return None
    found = (build_appointment(item, pages) for item in _items(answer, "termine", 5))
    return [appointment for appointment in found if appointment is not None]


# „Termin wahrnehmen“ sagt nichts, was der Termin nicht schon sagt
FILLERS = {"termin", "wahrnehmen", "teilnahme", "teilnehmen", "erscheinen", "kommen"}


def _is_appointment(deadline: ExtractedDeadline, appointments: list[ExtractedAppointment]) -> bool:
    """Hat die KI denselben Termin auch als Frist genannt? Nur, wenn die Frist nichts sagt, was nicht im Termin steht.

    „Geld für den Ausflug mitgeben“ am selben Tag bleibt eine Aufgabe. Doppelt ist besser als eine verlorene Frist.
    """
    words = _words(deadline.beschreibung) - FILLERS
    return deadline.art == "festes_datum" and any(
        appointment.tag == deadline.faellig_am and words <= _words(f"{appointment.titel} {appointment.ort}")
        for appointment in appointments
    )


def _words(text: str) -> set[str]:
    return {word for word in re.findall(r"[^\W\d_]+", text.lower()) if len(word) > 4}


def extract(pages: list[PageText], model: JsonModel, max_chars: int = DEFAULT_MAX_CHARS) -> ExtractionResult:
    """Typ und Felder für ein Dokument. Wirft ``ExtractionUnavailableError`` oder ``ExtractionInvalidError``."""
    started = time.perf_counter()
    used_model = model.model_name  # vorher merken: Das Modell kann währenddessen gewechselt werden
    text, truncated = prompt_text(pages, max_chars)
    if not text.strip():
        raise ExtractionInvalidError("Kein Text zum Auswerten.")

    answer = model.complete_json(
        TYPE_SYSTEM, TYPE_USER.format(types=", ".join(DOCUMENT_TYPES), text=text[:TYPE_INPUT_CHARS]), type_schema(), 50
    )
    doc_type = answer.get("typ")
    if doc_type not in DOCUMENT_TYPES:
        raise ExtractionInvalidError(f"Unbekannter Dokumenttyp in der Antwort: {str(doc_type)[:50]}")

    data = model.complete_json(
        FIELDS_SYSTEM, FIELDS_USER.format(doc_type=doc_type, text=text), fields_schema(doc_type), 1500
    )
    fields = [build_field(spec, data.get(spec.key), pages) for spec in fields_for(doc_type)]
    doc_date = next((parse_date(f.wert) for f in fields if f.key == "dokumentdatum" and f.wert), None)
    deadlines = [build_deadline(d, pages, doc_date) for d in _items(data, "fristen", 5)]
    appointments = find_appointments(text, pages, model)
    deadlines = [deadline for deadline in deadlines if not _is_appointment(deadline, appointments or [])]
    amounts = [
        {
            "bezeichnung": str(item.get("bezeichnung") or ""),
            "betrag": parse_amount(item.get("betrag")),
            "roh": item.get("betrag"),
            "quelle": _page_label(locate("amount", str(item.get("betrag")), pages)),
        }
        for item in _items(data, "betraege", 8)
    ]
    return ExtractionResult(
        doc_type=doc_type,
        fields=fields,
        deadlines=deadlines,
        amounts=amounts,
        appointments=appointments,
        truncated=truncated,
        seconds=round(time.perf_counter() - started, 1),
        model_name=used_model,
        raw={"typ": answer, "felder": data},
    )
