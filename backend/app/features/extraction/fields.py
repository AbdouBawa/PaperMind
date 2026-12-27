"""Welche Angaben ausgelesen werden: Felder je Dokumenttyp, JSON-Schemas und Prompts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.document_types import DOCUMENT_TYPES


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


FIELD_KINDS = {spec.key: spec.kind for spec in (*BASE_FIELDS, *(s for group in GROUP_FIELDS.values() for s in group))}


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


def appointments_schema() -> dict[str, Any]:
    item = {
        "type": "object",
        "properties": {
            "titel": {"type": "string", "description": "kurz, z. B. 'Zahnarzt: Vorsorge'"},
            "datum": {"type": "string", "description": "wie im Text"},
            "beginn": {**NULLABLE, "description": "Uhrzeit wie im Text"},
            "ende": {**NULLABLE, "description": "Uhrzeit wie im Text"},
            "ort": NULLABLE,
        },
        "required": ["titel", "datum", "beginn", "ende", "ort"],
    }
    return {"type": "object", "properties": {"termine": {"type": "array", "items": item}}, "required": ["termine"]}


# Eigener Aufruf: Zusammen mit den Feldern abgefragt, verlor das Modell Fristen (docs/messungen.md, Abschnitt 9)
APPOINTMENTS_SYSTEM = (
    "Du suchst in deutschen Schreiben künftige Termine, zu denen der Empfänger kommen oder da sein soll, z. B. "
    "Arzttermin, Vorladung, Prüfung, Elternabend, Ausflug, Ablesung. Nenne jeden einzeln, höchstens 5, Datum und "
    "Uhrzeit wie im Text. Keine Öffnungszeiten, keine vergangenen Ereignisse, keine Fristen wie 'zahlen bis'. "
    "Gibt es keinen Termin, gib eine leere Liste zurück."
)


APPOINTMENTS_USER = "Text:\n{text}"
