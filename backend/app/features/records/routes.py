"""Angaben eines Dokuments: ansehen, entscheiden, zurücknehmen."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.repositories.changes import PERSON_KEY, ChangeRepository
from app.db.repositories.persons import PersonRepository
from app.db.repositories.records import REVIEW_KEYS, RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError
from app.features.persons.schemas import DocumentPersonOut
from app.features.persons.service import PersonService
from app.features.records.schemas import (
    AcceptedProposals,
    ChangeOut,
    FieldDecision,
    RecordFieldOut,
    RecordOut,
    SyncOut,
)
from app.features.records.service import RecordService
from app.paperless.client import PROTECTED_DOCUMENT_IDS
from app.web.deps import get_app_settings, get_session

router = APIRouter(tags=["Angaben"])

Db = Annotated[Session, Depends(get_session)]
Config = Annotated[Settings, Depends(get_app_settings)]


def _record(session: Session, settings: Settings, upload_id: int) -> RecordOut:
    upload = UploadRepository(session).get(upload_id)
    fields = RecordRepository(session).fields(upload_id)
    if upload is None or not fields:
        raise NotFoundError("Zu diesem Dokument gibt es noch keine Angaben.")
    changes = ChangeRepository(session)
    labels = {field.key: field.label for field in fields} | {PERSON_KEY: "Person"}
    newest = changes.newest_ids(upload_id)
    link = PersonRepository(session).link(upload_id)
    person = DocumentPersonOut.model_validate(PersonService(session).describe(link)) if link else None
    waiting = changes.waiting_for(upload_id)
    return RecordOut(
        upload_id=upload_id,
        fields=[RecordFieldOut.model_validate(field) for field in fields],
        person=person,
        needs_review=any(field.open and field.key in REVIEW_KEYS for field in fields)
        or (person is not None and person.needs_review),
        history=[
            ChangeOut(
                id=entry.id,
                key=entry.field,
                label=labels.get(entry.field, entry.field),
                old_value=entry.old_value,
                new_value=entry.new_value,
                source=entry.source,
                changed_at=entry.changed_at,
                can_undo=entry.id in newest and entry.before is not None and entry.field in labels,
            )
            for entry in changes.history(upload_id)
        ],
        sync=SyncOut(
            automatic=settings.paperless_auto_write,
            protected=upload.paperless_doc_id in PROTECTED_DOCUMENT_IDS,
            waiting=len(waiting),
            error=next((item.error_text for item in waiting if item.error_text), None),
        ),
    )


@router.get("/uploads/{upload_id}/record")
def get_record(upload_id: int, session: Db, settings: Config) -> RecordOut:
    return _record(session, settings, upload_id)


@router.put("/uploads/{upload_id}/fields/{key}")
def decide_field(upload_id: int, key: str, body: FieldDecision, session: Db, settings: Config) -> RecordOut:
    """Übernehmen, ändern (``value``) oder verwerfen (``null``). Gilt sofort, Paperless folgt im Hintergrund."""
    RecordService(session).decide(upload_id, key, body.value)
    return _record(session, settings, upload_id)


@router.post("/uploads/{upload_id}/accept")
def accept_proposals(upload_id: int, body: AcceptedProposals, session: Db, settings: Config) -> RecordOut:
    """„Alles stimmt“: übernimmt die gezeigten Vorschläge auf einmal."""
    RecordService(session).accept(upload_id, body.values)
    return _record(session, settings, upload_id)


@router.post("/uploads/{upload_id}/confirm")
def confirm_record(upload_id: int, session: Db, settings: Config) -> RecordOut:
    """Bestätigt alles, was nicht mehr offen ist, und trägt es in Paperless ein."""
    RecordService(session).confirm(upload_id)
    return _record(session, settings, upload_id)


@router.post("/changes/{change_id}/undo")
def undo_change(change_id: int, session: Db, settings: Config) -> RecordOut:
    return _record(session, settings, RecordService(session).undo(change_id))
