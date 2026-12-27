"""Datenzugriff für Personen, Schreibweisen und die Zuordnung zu Dokumenten."""

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.db.models import ChangeSource, DocumentPerson, Person, PersonLinkStatus, PersonSpelling, Upload, UploadStatus
from app.db.repositories.changes import PERSON_KEY, ChangeRepository


class PersonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._changes = ChangeRepository(session)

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
        # Der neue Name muss auch an die Dokumente in Paperless
        mirrored = select(DocumentPerson.upload_id).where(
            DocumentPerson.person_id == person.id, DocumentPerson.mirrored
        )
        for upload_id in self._session.scalars(mirrored).all():
            self._changes.mark(upload_id, PERSON_KEY)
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
        for link in self._session.scalars(select(DocumentPerson).where(DocumentPerson.person_id == person_id)).all():
            # Nicht zurücknehmbar: Die alte Person gibt es danach nicht mehr
            self.change_link(
                link,
                person_id=target_id,
                status=status,
                source=ChangeSource.HUMAN,
                mirrored=link.mirrored and target_id is not None,
                undoable=False,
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

    def links(self, upload_ids: list[int] | None) -> dict[int, DocumentPerson]:
        """Zuordnungen zu diesen Uploads, ``None``: zu allen."""
        query = select(DocumentPerson)
        if upload_ids is not None:
            query = query.where(DocumentPerson.upload_id.in_(upload_ids))
        return {row.upload_id: row for row in self._session.scalars(query)}

    def upload_ids(self, person_ids: list[int]) -> set[int]:
        """Alle Dokumente, die einer dieser Personen gehören."""
        query = select(DocumentPerson.upload_id).where(DocumentPerson.person_id.in_(person_ids))
        return set(self._session.scalars(query))

    def unclear(self) -> list[DocumentPerson]:
        query = select(DocumentPerson).where(DocumentPerson.status == PersonLinkStatus.UNCLEAR.value)
        return list(self._session.scalars(query))

    def new_link(self, upload_id: int, read_name: str | None) -> DocumentPerson:
        link = DocumentPerson(
            upload_id=upload_id,
            status=PersonLinkStatus.MISSING.value,
            read_name=read_name,
            source=ChangeSource.AI.value,
            mirrored=False,
        )
        self._session.add(link)
        return link

    def change_link(
        self,
        link: DocumentPerson,
        *,
        person_id: int | None,
        status: PersonLinkStatus,
        source: ChangeSource,
        mirrored: bool,
        by: ChangeSource | None = None,
        undoable: bool = True,
    ) -> None:
        """Ordnet zu, schreibt den Verlauf und merkt die Person für Paperless vor. Festschreiben macht der Aufrufer."""
        if link.person_id != person_id:
            before = {
                "person_id": link.person_id,
                "status": link.status,
                "source": link.source,
                "mirrored": link.mirrored,
            }
            self._changes.log(
                link.upload_id,
                PERSON_KEY,
                self._name(link.person_id),
                self._name(person_id),
                by or source,
                before if undoable else None,
            )
        touched = link.mirrored or mirrored
        link.person_id, link.status = person_id, status.value
        link.source, link.mirrored = source.value, mirrored
        if touched:
            self._changes.mark(link.upload_id, PERSON_KEY)

    def _name(self, person_id: int | None) -> str | None:
        person = self.get(person_id) if person_id is not None else None
        return person.name if person else None

    def document_counts(self) -> dict[int, int]:
        """Dokumente je Person, ohne abgelehnte Importe."""
        rows = self._session.execute(
            select(DocumentPerson.person_id, func.count())
            .join(Upload, Upload.id == DocumentPerson.upload_id)
            .where(DocumentPerson.person_id.is_not(None), Upload.status != UploadStatus.FAILED.value)
            .group_by(DocumentPerson.person_id)
        )
        return {person_id: count for person_id, count in rows if person_id is not None}
