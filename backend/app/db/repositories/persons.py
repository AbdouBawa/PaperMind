"""Datenzugriff für Personen, Schreibweisen und die Zuordnung zu Dokumenten."""

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.db.models import ChangeSource, DocumentPerson, Person, PersonLinkStatus, PersonSpelling, Upload, UploadStatus


class PersonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ---------------------------------------------------------------- Personen

    def list_all(self) -> list[Person]:
        return list(self._session.scalars(select(Person).order_by(func.lower(Person.name), Person.id)))

    def get(self, person_id: int) -> Person | None:
        return self._session.get(Person, person_id)

    def create(self, name: str, keys: set[str]) -> Person:
        person = Person(name=name)
        self._session.add(person)
        self._session.flush()
        self.remember(person.id, keys)
        return person

    def rename(self, person: Person, name: str, key: str) -> None:
        person.name = name
        self.remember(person.id, {key})
        self._session.commit()

    def merge(self, source: Person, target: Person) -> None:
        """Alle Dokumente und Schreibweisen von ``source`` gehen auf ``target`` über, in einer Transaktion."""
        self._move_documents(source.id, target.id)
        self._session.execute(
            update(PersonSpelling).where(PersonSpelling.person_id == source.id).values(person_id=target.id)
        )
        self._session.delete(source)
        self._session.commit()

    def delete(self, person: Person, replacement_id: int | None) -> None:
        """Löscht die Person. Ihre Dokumente gehen an den Ersatz oder stehen danach ohne Person da."""
        self._move_documents(person.id, replacement_id)
        self._session.execute(delete(PersonSpelling).where(PersonSpelling.person_id == person.id))
        self._session.delete(person)
        self._session.commit()

    def _move_documents(self, person_id: int, target_id: int | None) -> None:
        # Die Wahl trifft immer ein Mensch, darum darf die KI diese Dokumente danach nicht neu zuordnen
        status = PersonLinkStatus.ASSIGNED if target_id is not None else PersonLinkStatus.MISSING
        self._session.execute(
            update(DocumentPerson)
            .where(DocumentPerson.person_id == person_id)
            .values(person_id=target_id, status=status.value, source=ChangeSource.HUMAN.value)
        )

    # ------------------------------------------------------------ Schreibweisen

    def spellings(self) -> dict[str, int]:
        return {row.key: row.person_id for row in self._session.scalars(select(PersonSpelling))}

    def remember(self, person_id: int, keys: set[str]) -> None:
        """Merkt Schreibweisen. Gehört eine schon jemand anderem, zählt die neue Entscheidung."""
        for key in keys:
            self._session.merge(PersonSpelling(key=key, person_id=person_id))

    # --------------------------------------------------------------- Dokumente

    def link(self, upload_id: int) -> DocumentPerson | None:
        return self._session.get(DocumentPerson, upload_id)

    def links(self, upload_ids: list[int]) -> dict[int, DocumentPerson]:
        if not upload_ids:
            return {}
        rows = self._session.scalars(select(DocumentPerson).where(DocumentPerson.upload_id.in_(upload_ids)))
        return {row.upload_id: row for row in rows}

    def unclear(self) -> list[DocumentPerson]:
        query = select(DocumentPerson).where(DocumentPerson.status == PersonLinkStatus.UNCLEAR.value)
        return list(self._session.scalars(query))

    def set_link(
        self,
        upload_id: int,
        *,
        person_id: int | None,
        status: PersonLinkStatus,
        source: ChangeSource,
        read_name: str | None,
    ) -> DocumentPerson:
        row = self.link(upload_id) or DocumentPerson(upload_id=upload_id)
        row.person_id = person_id
        row.status = status.value
        row.source = source.value
        row.read_name = read_name
        self._session.add(row)
        self._session.commit()
        return row

    def document_counts(self) -> dict[int, int]:
        """Dokumente je Person, ohne abgelehnte Importe."""
        rows = self._session.execute(
            select(DocumentPerson.person_id, func.count())
            .join(Upload, Upload.id == DocumentPerson.upload_id)
            .where(DocumentPerson.person_id.is_not(None), Upload.status != UploadStatus.FAILED.value)
            .group_by(DocumentPerson.person_id)
        )
        return {person_id: count for person_id, count in rows if person_id is not None}
