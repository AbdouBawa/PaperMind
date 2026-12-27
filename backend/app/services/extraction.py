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

import copy
import json
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Protocol

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Extraction, ExtractionStatus, UploadStatus
from app.db.repositories import ChunkRepository, ExtractionRepository, UploadRepository
from app.document_types import DOCUMENT_TYPES
from app.errors import AppError
from app.services.deadlines import compute_deadline

# Obergrenze für den Text im Prompt (Zeichen). Längere Dokumente werden gekürzt, das wird im Ergebnis vermerkt.
DEFAULT_MAX_CHARS = 36000
# Für den Typ reicht der Anfang
TYPE_INPUT_CHARS = 4000

SAFE, UNSURE, WORDED, MISSING = 0.95, 0.5, 0.7, 0.0


class ExtractionUnavailableError(AppError):
    """Das Sprachmodell ist nicht erreichbar."""

    status_code = 503
    code = "extraction_unavailable"


class ExtractionInvalidError(AppError):
    """Das Sprachmodell hat eine Antwort geschickt, die nicht zum Schema passt."""

    status_code = 502
    code = "extraction_invalid"


class ExtractionNotReadyError(AppError):
    """Der Upload wurde noch nicht gelesen, es gibt keinen Text."""

    status_code = 409
    code = "not_read"


# --- Felder ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    kind: str  # text | date | amount | worded (vom Modell formuliert, nicht wörtlich prüfbar)
    hint: str = ""


BASE_FIELDS = (
    FieldSpec("titel", "Titel", "worded", "kurzer Titel, z. B. 'Bürgergeld-Bescheid Februar 2023'"),
    FieldSpec("absender", "Absender", "text", "Behörde oder Firma, die das Dokument geschickt hat"),
    FieldSpec("empfaenger", "Empfänger", "text", "Name der Person, an die das Dokument gerichtet ist"),
    FieldSpec("dokumentdatum", "Dokumentdatum", "date", "Datum des Schreibens, wie im Text"),
    FieldSpec("betreff", "Betreff", "text", "Betreffzeile, wörtlich"),
    FieldSpec(
        "aktenzeichen_oder_kundennummer",
        "Aktenzeichen / Kundennummer",
        "text",
        "Aktenzeichen, Kunden-, Steuer- oder BG-Nummer, wörtlich",
    ),
    FieldSpec("gesamtbetrag", "Betrag", "amount", "wichtigster Gesamtbetrag, wie im Text, z. B. '1.644,92 EUR'"),
    FieldSpec("zusammenfassung", "Zusammenfassung", "worded", "ein bis zwei Sätze: worum geht es?"),
)

GROUP_FIELDS: dict[str, tuple[FieldSpec, ...]] = {
    "rechnung": (
        FieldSpec("rechnungsnummer", "Rechnungsnummer", "text", "wörtlich"),
        FieldSpec("zahlungsziel", "Zahlungsziel", "date", "zahlen bis, wie im Text"),
    ),
    "bescheid": (
        FieldSpec("zeitraum_von", "Zeitraum von", "date", "Beginn des Bewilligungs- oder Abrechnungszeitraums"),
        FieldSpec("zeitraum_bis", "Zeitraum bis", "date", "Ende des Zeitraums"),
        FieldSpec("widerspruchsfrist", "Widerspruchsfrist", "text", "Regel wörtlich, z. B. 'innerhalb eines Monats'"),
    ),
    "vertrag": (
        FieldSpec("vertragsnummer", "Vertragsnummer", "text", "wörtlich"),
        FieldSpec("vertragsbeginn", "Vertragsbeginn", "date", "wie im Text"),
        FieldSpec("kuendigungsfrist", "Kündigungsfrist", "text", "Regel wörtlich"),
    ),
}

TYPE_GROUP = {
    "Rechnung": "rechnung",
    "Quittung/Beleg": "rechnung",
    "Mahnung": "rechnung",
    "Behördenbescheid": "bescheid",
    "Steuer": "bescheid",
    "Vertrag": "vertrag",
    "Versicherung": "vertrag",
    "Kündigung": "vertrag",
}


def fields_for(doc_type: str) -> tuple[FieldSpec, ...]:
    return BASE_FIELDS + GROUP_FIELDS.get(TYPE_GROUP.get(doc_type, ""), ())


NULLABLE = {"type": ["string", "null"]}


def type_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {"typ": {"type": "string", "enum": list(DOCUMENT_TYPES)}},
        "required": ["typ"],
    }


def fields_schema(doc_type: str) -> dict[str, Any]:
    props: dict[str, Any] = {f.key: {**NULLABLE, "description": f.hint} for f in fields_for(doc_type)}
    props["betraege"] = {
        "type": "array",
        "description": "wichtige Beträge, höchstens 8",
        "items": {
            "type": "object",
            "properties": {"bezeichnung": {"type": "string"}, "betrag": {"type": "string"}},
            "required": ["bezeichnung", "betrag"],
        },
    }
    props["fristen"] = {
        "type": "array",
        "description": "echte Fristen oder Aufgaben für den Empfänger, höchstens 5",
        "items": {
            "type": "object",
            "properties": {
                "beschreibung": {"type": "string"},
                "art": {"type": "string", "enum": ["festes_datum", "relativ", "ohne_datum"]},
                "datum": NULLABLE,
                "regel": NULLABLE,
            },
            "required": ["beschreibung", "art", "datum", "regel"],
        },
    }
    return {"type": "object", "properties": props, "required": list(props)}


TYPE_SYSTEM = "Du ordnest deutsche Dokumente ein. Antworte nur mit dem JSON."
TYPE_USER = "Welcher Dokumenttyp ist das? Erlaubt: {types}. Wenn nichts passt: Sonstiges.\n\nText:\n{text}"

FIELDS_SYSTEM = (
    "Du liest Felder aus deutschen Dokumenten aus. Regeln: Übernimm Werte wörtlich so, wie sie im Text stehen "
    "(Datum und Betrag nicht umrechnen). Steht ein Wert nicht im Text, setze null. Erfinde nichts, rate keine Nummern. "
    "Fristen: art=festes_datum nur, wenn ein Datum genannt ist (dann datum), art=relativ bei Regeln wie "
    "'innerhalb eines Monats nach Bekanntgabe' (dann regel wörtlich, datum null), sonst ohne_datum."
)
FIELDS_USER = "Dokumenttyp: {doc_type}\n\nText:\n{text}"


# --- Modell ------------------------------------------------------------------------------------------------------


class JsonModel(Protocol):
    model_name: str

    def complete_json(self, system: str, user: str, schema: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        """Antwort des Modells als JSON-Objekt. Fehler: ``ExtractionUnavailableError``/``ExtractionInvalidError``."""


class LmStudioJsonModel:
    def __init__(self, base_url: str, model_name: str, timeout: float = 300) -> None:
        self.model_name = model_name
        self._url = f"{base_url.rstrip('/')}/v1/chat/completions"
        self._timeout = timeout

    def complete_json(self, system: str, user: str, schema: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        body = {
            "model": self.model_name,
            "temperature": 0,
            "max_tokens": max_tokens,
            "reasoning_effort": "none",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "antwort", "strict": True, "schema": schema},
            },
        }
        try:
            response = httpx.post(self._url, json=body, timeout=self._timeout)
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"] or ""
        except httpx.HTTPError as error:
            raise ExtractionUnavailableError(
                f"Das Sprachmodell antwortet nicht. Läuft LM Studio mit {self.model_name}? ({type(error).__name__})"
            ) from error
        except (KeyError, IndexError, ValueError) as error:
            raise ExtractionInvalidError("Das Sprachmodell hat eine unerwartete Antwort geschickt.") from error
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
        try:
            data = json.loads(text)
        except ValueError as error:
            raise ExtractionInvalidError("Die Antwort des Sprachmodells ist kein gültiges JSON.") from error
        if not isinstance(data, dict):
            raise ExtractionInvalidError("Die Antwort des Sprachmodells ist kein JSON-Objekt.")
        return data


# --- Text --------------------------------------------------------------------------------------------------------


@dataclass
class PageText:
    page: int
    text: str


def pages_from_chunks(chunks: list[tuple[str, list[str], list[int]]]) -> list[PageText]:
    """Fügt Chunks (Text, Überschriften, Seiten) in Lesereihenfolge zu Seitentexten zusammen."""
    pages: dict[int, list[str]] = {}
    last_heading: str | None = None
    for text, headings, chunk_pages in chunks:
        page = chunk_pages[0] if chunk_pages else 0
        heading = " › ".join(headings) if headings else None
        lines = pages.setdefault(page, [])
        if heading and heading != last_heading and heading not in text:
            lines.append(f"## {heading}")
        last_heading = heading
        lines.append(text)
    return [PageText(p, "\n".join(lines)) for p, lines in sorted(pages.items())]


def prompt_text(pages: list[PageText], max_chars: int) -> tuple[str, bool]:
    text = "\n\n".join(f"=== Seite {p.page} ===\n{p.text}" if p.page else p.text for p in pages)
    if len(text) <= max_chars:
        return text, False
    return text[:max_chars] + "\n[… gekürzt]", True


# --- Umrechnen und Belegen ---------------------------------------------------------------------------------------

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


# --- Ergebnis ----------------------------------------------------------------------------------------------------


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
class ExtractionResult:
    doc_type: str
    fields: list[ExtractedField]
    deadlines: list[ExtractedDeadline]
    amounts: list[dict[str, Any]]
    truncated: bool
    seconds: float
    model_name: str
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
    rule = item.get("regel") or None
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
    deadlines = [build_deadline(d, pages, doc_date) for d in (data.get("fristen") or [])[:5] if isinstance(d, dict)]
    amounts = []
    for item in (data.get("betraege") or [])[:8]:
        if isinstance(item, dict):
            value = parse_amount(item.get("betrag"))
            amounts.append(
                {
                    "bezeichnung": str(item.get("bezeichnung") or ""),
                    "betrag": value,
                    "roh": item.get("betrag"),
                    "quelle": _page_label(locate("amount", str(item.get("betrag")), pages)),
                }
            )
    return ExtractionResult(
        doc_type=doc_type,
        fields=fields,
        deadlines=deadlines,
        amounts=amounts,
        truncated=truncated,
        seconds=round(time.perf_counter() - started, 1),
        model_name=used_model,
        raw={"typ": answer, "felder": data},
    )


# --- Dienst mit Datenbank ----------------------------------------------------------------------------------------


class ExtractionService:
    """Holt den gelesenen Text eines Uploads aus den Chunks, ruft ``extract`` auf und speichert das Ergebnis."""

    def __init__(
        self, session_factory: sessionmaker[Session], model: JsonModel, max_chars: int = DEFAULT_MAX_CHARS
    ) -> None:
        self._session_factory = session_factory
        self._model = model
        self._max_chars = max_chars

    @property
    def model_name(self) -> str:
        return self._model.model_name

    def set_model(self, name: str) -> None:
        """Wechselt das Modell für alle folgenden Auswertungen (gilt bis zum Neustart)."""
        self._model.model_name = name

    def run(self, upload_id: int, *, raise_errors: bool = False) -> Extraction | None:
        """Extrahiert und speichert. Fehler stehen danach in der Tabelle; mit ``raise_errors`` auch als Ausnahme."""
        with self._session_factory() as session:
            repo = ExtractionRepository(session)
            chunks = ChunkRepository(session).for_upload(upload_id)
            if not chunks:
                error = ExtractionNotReadyError("Das Dokument wurde noch nicht gelesen (keine Abschnitte).")
                repo.set(upload_id, ExtractionStatus.FAILED, error_text=error.detail, doc_type=None, result_json=None)
                if raise_errors:
                    raise error
                return repo.get(upload_id)
            pages = pages_from_chunks([(c.text, json.loads(c.headings_json), json.loads(c.pages_json)) for c in chunks])
            repo.set(upload_id, ExtractionStatus.RUNNING, error_text=None)
            started = time.perf_counter()
            # Modell für diese Auswertung festhalten: Ein Wechsel mitten drin gilt erst für die nächste
            model = copy.copy(self._model)
            model_name = model.model_name
            try:
                result = extract(pages, model, self._max_chars)
            except AppError as error:
                repo.set(
                    upload_id,
                    ExtractionStatus.FAILED,
                    error_text=error.detail,
                    model_name=model_name,
                    seconds=round(time.perf_counter() - started, 1),
                )
                if raise_errors:
                    raise
                return repo.get(upload_id)
            except Exception as error:
                # Unerwartetes (kein AppError): nie auf „läuft“ stehen lassen, sonst fragt die Oberfläche endlos nach
                repo.set(
                    upload_id,
                    ExtractionStatus.FAILED,
                    model_name=model_name,
                    error_text=f"Auswertung gescheitert: {str(error)[:300] or type(error).__name__}",
                    seconds=round(time.perf_counter() - started, 1),
                )
                raise
            # Während der Auswertung kann Paperless den Import abgelehnt haben; dann wurde alles schon entfernt
            session.expire_all()
            upload = UploadRepository(session).get(upload_id)
            if upload is not None and upload.status == UploadStatus.FAILED.value:
                existing = repo.get(upload_id)
                if existing is not None:
                    session.delete(existing)
                    session.commit()
                return None
            return repo.set(
                upload_id,
                ExtractionStatus.DONE,
                doc_type=result.doc_type,
                model_name=result.model_name,
                seconds=result.seconds,
                error_text=None,
                result_json=json.dumps(result.to_json(), ensure_ascii=False),
            )
