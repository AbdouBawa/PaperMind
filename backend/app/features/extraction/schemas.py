"""Antwortformat der KI-Extraktion. Felder und Fristen im Format der Prüfansicht (``frontend/src/lib/review.ts``)."""

import json

from pydantic import BaseModel

from app.db.models import Extraction, ExtractionStatus, Upload
from app.features.persons.schemas import DocumentPersonOut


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
    """Ein Dokument für die Prüfansicht. ``felder`` enthält vorne den Typ als eigenes Feld."""

    upload_id: int
    filename: str
    paperless_doc_id: int | None
    chosen_type: str
    ai_type: str | None
    type_matches: bool | None
    titel: str
    felder: list[ExtractedFieldOut]
    fristen: list[ExtractedDeadlineOut]
    # ``None`` nur, wenn die Zuordnung noch fehlt
    person: DocumentPersonOut | None
    truncated: bool
    model: str | None


def review_item(upload: Upload, row: Extraction, person: DocumentPersonOut | None) -> ReviewItemOut:
    out = extraction_out(upload, row)
    # Typ als Feld: „sicher“, wenn er zur Wahl beim Upload passt, sonst „unsicher“ (die Wahl wird angezeigt)
    type_field = ExtractedFieldOut(
        key="typ",
        label="Dokumenttyp",
        wert=out.ai_type,
        konfidenz=0.95 if out.type_matches else 0.5,
        quelle=f"deine Wahl beim Hochladen: {upload.chosen_type}",
    )
    title = next((f.wert for f in out.fields if f.key == "titel" and f.wert), None) or upload.filename
    return ReviewItemOut(
        upload_id=upload.id,
        filename=upload.filename,
        paperless_doc_id=upload.paperless_doc_id,
        chosen_type=upload.chosen_type,
        ai_type=out.ai_type,
        type_matches=out.type_matches,
        titel=title,
        felder=[type_field, *out.fields],
        fristen=out.deadlines,
        person=person,
        truncated=out.truncated,
        model=out.model,
    )
