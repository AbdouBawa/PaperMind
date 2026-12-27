"""Antwortformat der KI-Extraktion. Felder und Fristen im Format der Prüfansicht (``frontend/src/lib/review.ts``)."""

import json

from pydantic import BaseModel

from app.db.models import Extraction, ExtractionStatus, Upload
from app.features.persons.schemas import DocumentPersonOut
from app.features.records.schemas import RecordFieldOut


class ExtractedFieldOut(BaseModel):
    key: str
    label: str
    wert: str | None
    # Feste Regel, keine Wahrscheinlichkeit: 0,95 im Text belegt, 0,7 von der KI formuliert, 0,5 nicht belegt, 0 leer
    konfidenz: float
    quelle: str | None
    roh: str | None = None


class ExtractedDeadlineOut(BaseModel):
    beschreibung: str
    art: str  # festes_datum | relativ | ohne_datum
    faellig_am: str | None
    regel: str | None
    quelle: str | None
    konfidenz: float
    berechnung: str | None = None


class ExtractedAmountOut(BaseModel):
    bezeichnung: str
    betrag: float | None
    roh: str | None
    quelle: str | None


class ExtractionOut(BaseModel):
    upload_id: int
    status: ExtractionStatus
    chosen_type: str
    ai_type: str | None
    # Stimmt der KI-Typ mit der Wahl beim Upload überein? ``None``, solange es keinen KI-Typ gibt
    type_matches: bool | None
    fields: list[ExtractedFieldOut] = []
    deadlines: list[ExtractedDeadlineOut] = []
    amounts: list[ExtractedAmountOut] = []
    truncated: bool = False
    model: str | None
    seconds: float | None
    error: str | None


def extraction_out(upload: Upload, row: Extraction) -> ExtractionOut:
    result = json.loads(row.result_json) if row.result_json else {}
    return ExtractionOut(
        upload_id=upload.id,
        status=ExtractionStatus(row.status),
        chosen_type=upload.chosen_type,
        ai_type=row.doc_type,
        type_matches=(row.doc_type == upload.chosen_type) if row.doc_type else None,
        fields=result.get("fields", []),
        deadlines=result.get("deadlines", []),
        amounts=result.get("amounts", []),
        truncated=result.get("truncated", False),
        model=row.model_name,
        seconds=row.seconds,
        error=row.error_text,
    )


class ReviewItemOut(BaseModel):
    """Ein Dokument, bei dem der Mensch noch etwas entscheiden muss."""

    upload_id: int
    filename: str
    paperless_doc_id: int | None
    title: str
    fields: list[RecordFieldOut]
    # ``None`` nur, wenn die Zuordnung noch fehlt
    person: DocumentPersonOut | None
    deadlines: list[ExtractedDeadlineOut]
    truncated: bool
    model: str | None


def review_item(
    upload: Upload, row: Extraction, fields: list[RecordFieldOut], person: DocumentPersonOut | None
) -> ReviewItemOut:
    out = extraction_out(upload, row)
    title = next((f.value for f in fields if f.key == "titel" and f.value), None) or upload.filename
    return ReviewItemOut(
        upload_id=upload.id,
        filename=upload.filename,
        paperless_doc_id=upload.paperless_doc_id,
        title=title,
        fields=fields,
        person=person,
        deadlines=out.deadlines,
        truncated=out.truncated,
        model=out.model,
    )
