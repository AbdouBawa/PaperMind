"""Kisten für das Papier und der Ablageort eines Dokuments (F02)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import Box, Upload
from app.db.repositories.boxes import BoxRepository
from app.db.repositories.read_states import ReadStateRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import AppError, NotFoundError, ValidationError
from app.features.boxes.schemas import BoxOut, BoxUpdate, PlaceIn, PlaceOut
from app.places import dump_places, known, load_places, place_text, spread
from app.web.deps import get_session

router = APIRouter(tags=["Kisten"])

Db = Annotated[Session, Depends(get_session)]


class BoxInUseError(AppError):
    status_code = 409
    code = "box_in_use"


@router.get("/boxes")
def list_boxes(session: Db) -> list[BoxOut]:
    boxes = BoxRepository(session)
    counts = boxes.document_counts()
    return [_box_out(box, counts[box.number]) for box in boxes.list_all()]


@router.post("/boxes", status_code=201)
def create_box(session: Db) -> BoxOut:
    """Legt die nächste Kiste an. Sie ist dann aktiv, die Zählung beginnt bei 1."""
    return _box_out(BoxRepository(session).add(), 0)


@router.patch("/boxes/{number}")
def update_box(number: int, body: BoxUpdate, session: Db) -> BoxOut:
    boxes = BoxRepository(session)
    box = _box(boxes, number)
    if body.active or box.active:
        boxes.activate(number if body.active else None)
    session.refresh(box)
    return _box_out(box, boxes.document_counts()[number])


@router.delete("/boxes/{number}", status_code=204)
def delete_box(number: int, session: Db, with_places: bool = False) -> None:
    """Löscht eine Kiste. Liegen Dokumente darin, nur mit ``with_places``: Sie haben danach keinen Ablageort mehr."""
    boxes = BoxRepository(session)
    box = _box(boxes, number)
    documents = boxes.document_counts()[number]
    if documents and not with_places:
        raise BoxInUseError(
            f"In Kiste {number} liegen inzwischen Dokumente ({documents}). Bitte noch einmal bestätigen."
        )
    boxes.delete(box)


@router.get("/uploads/{upload_id}/place")
def get_place(upload_id: int, session: Db) -> PlaceOut:
    return _place_out(_upload(session, upload_id))


@router.put("/uploads/{upload_id}/place")
def set_place(upload_id: int, body: PlaceIn, session: Db) -> PlaceOut:
    """Setzt oder entfernt den Ablageort von Hand. Andere Dokumente bleiben, wo sie sind."""
    upload = _upload(session, upload_id)
    boxes = BoxRepository(session)
    place = None
    if body.box is not None and body.first_sheet is not None:
        _box(boxes, body.box)
        last = body.last_sheet or body.first_sheet
        state = ReadStateRepository(session).get(upload_id)
        pages = len(load_places(upload.place)) or (state.pages if state is not None else None)
        if pages is not None and last - body.first_sheet + 1 > pages:
            raise ValidationError(f"Das Dokument hat {pages} Seite(n), so viele Blätter kann es nicht haben.")
        place = dump_places(spread(body.box, body.first_sheet, last, pages or 1))
    boxes.recount(upload, place)
    session.commit()
    return _place_out(upload)


def _box_out(box: Box, documents: int) -> BoxOut:
    return BoxOut(number=box.number, active=box.active, last_sheet=box.last_sheet, documents=documents)


def _place_out(upload: Upload) -> PlaceOut:
    places = known(upload.place)
    boxes, sheets = {box for box, _ in places}, [sheet for _, sheet in places]
    if len(boxes) != 1 or sheets[-1] - sheets[0] + 1 != len(sheets):
        # Keiner oder zusammengesetzt („Blatt 1, 3“): Als ein Bereich im Formular ginge etwas verloren
        return PlaceOut(text=place_text(upload.place), box=None, first_sheet=None, last_sheet=None)
    return PlaceOut(text=place_text(upload.place), box=places[0][0], first_sheet=sheets[0], last_sheet=sheets[-1])


def _box(boxes: BoxRepository, number: int) -> Box:
    box = boxes.get(number)
    if box is None:
        raise NotFoundError(f"Kiste {number} gibt es nicht.")
    return box


def _upload(session: Session, upload_id: int) -> Upload:
    upload = UploadRepository(session).get(upload_id)
    if upload is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    return upload
