"""Personen: auflisten, umbenennen, zusammenführen, löschen und einem Dokument zuordnen."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.models import Person
from app.db.repositories.persons import PersonRepository
from app.db.repositories.uploads import UploadRepository
from app.errors import NotFoundError, ValidationError
from app.features.persons.schemas import DocumentPersonOut, PersonChoice, PersonIn, PersonMerge, PersonOut
from app.features.persons.service import PersonService
from app.web.deps import get_session

router = APIRouter(tags=["Personen"])


def get_person_service(session: Annotated[Session, Depends(get_session)]) -> PersonService:
    return PersonService(session)


Service = Annotated[PersonService, Depends(get_person_service)]
Db = Annotated[Session, Depends(get_session)]


def _out(session: Session, person: Person) -> PersonOut:
    count = PersonRepository(session).document_counts().get(person.id, 0)
    return PersonOut(id=person.id, name=person.name, documents=count)


@router.get("/persons")
def list_persons(session: Db) -> list[PersonOut]:
    persons = PersonRepository(session)
    counts = persons.document_counts()
    return [PersonOut(id=p.id, name=p.name, documents=counts.get(p.id, 0)) for p in persons.list_all()]


@router.post("/persons", status_code=201)
def create_person(body: PersonIn, session: Db, service: Service) -> PersonOut:
    return _out(session, service.create(body.name))


@router.patch("/persons/{person_id}")
def rename_person(person_id: int, body: PersonIn, session: Db, service: Service) -> PersonOut:
    return _out(session, service.rename(person_id, body.name))


@router.post("/persons/{person_id}/merge")
def merge_person(person_id: int, body: PersonMerge, session: Db, service: Service) -> PersonOut:
    """Führt die Person mit ``into`` zusammen. Alle Dokumente und Schreibweisen gehen mit."""
    return _out(session, service.merge(person_id, body.into))


@router.delete("/persons/{person_id}", status_code=204)
def delete_person(
    person_id: int,
    service: Service,
    replacement_id: Annotated[int | None, Query(description="Bekommt die Dokumente")] = None,
    without_person: Annotated[bool, Query(description="Dokumente bleiben ohne Person")] = False,
) -> Response:
    service.delete(person_id, replacement_id, without_person)
    return Response(status_code=204)


@router.get("/uploads/{upload_id}/person")
def get_document_person(upload_id: int, session: Db, service: Service) -> DocumentPersonOut:
    link = PersonRepository(session).link(upload_id)
    if link is None:
        raise NotFoundError("Für dieses Dokument ist noch keine Person bestimmt.")
    return DocumentPersonOut.model_validate(service.describe(link))


@router.put("/uploads/{upload_id}/person")
def set_document_person(upload_id: int, body: PersonChoice, session: Db, service: Service) -> DocumentPersonOut:
    if UploadRepository(session).get(upload_id) is None:
        raise NotFoundError(f"Upload {upload_id} gibt es nicht.")
    if body.person_id is not None and body.new_name is not None:
        raise ValidationError("Bitte eine vorhandene Person oder einen neuen Namen angeben, nicht beides.")
    person_id = service.create(body.new_name).id if body.new_name is not None else body.person_id
    return DocumentPersonOut.model_validate(service.describe(service.choose(upload_id, person_id)))
