"""Datenzugriff für Personen, Schreibweisen und die Zuordnung zu Dokumenten."""

from collections import defaultdict

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.orm import Session

from app.db.models import (
    ChangeSource,
    DocumentOwner,
    DocumentPerson,
    GroupSpelling,
    Person,
    PersonLinkStatus,
    PersonSpelling,
    Upload,
    UploadStatus,
)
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
            DocumentPerson.upload_id.in_(self._owned_by([person.id])), DocumentPerson.mirrored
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
        for key, person_ids in self.group_spellings().items():
            if source.id in person_ids:
                self.remember_group(key, person_ids - {source.id} | {target.id})
        self._session.delete(source)
        self._session.commit()

    def delete(self, person: Person, replacement_id: int | None) -> None:
        """Löscht die Person. Ihre Dokumente gehen an den Ersatz oder an niemanden, andere Personen daran bleiben."""
        self._move_documents(person.id, replacement_id)
        self._session.execute(delete(PersonSpelling).where(PersonSpelling.person_id == person.id))
        # Die gemerkte Gruppe gibt es so nicht mehr: Beim nächsten Brief lieber wieder fragen
        for key, person_ids in self.group_spellings().items():
            if person.id in person_ids:
                self.remember_group(key, set())
        self._session.delete(person)
        self._session.commit()

    def _move_documents(self, person_id: int, target_id: int | None) -> None:
        for link in self._session.scalars(
            select(DocumentPerson).where(DocumentPerson.upload_id.in_(self._owned_by([person_id])))
        ).all():
            person_ids = self.owner_ids(link.upload_id) - {person_id}
            if target_id is not None:
                person_ids.add(target_id)
            # Die Wahl trifft immer ein Mensch, darum darf die KI diese Dokumente danach nicht neu zuordnen.
            # Nicht zurücknehmbar: Die alte Person gibt es danach nicht mehr
            self.change_link(
                link,
                person_ids=person_ids,
                status=PersonLinkStatus.ASSIGNED if person_ids else PersonLinkStatus.MISSING,
                source=ChangeSource.HUMAN,
                mirrored=link.mirrored and bool(person_ids),
                undoable=False,
            )

    # ------------------------------------------------------------ Schreibweisen

    def spellings(self) -> dict[str, int]:
        return {row.key: row.person_id for row in self._session.scalars(select(PersonSpelling))}

    def remember(self, person_id: int, keys: set[str]) -> None:
        """Merkt Schreibweisen. Gehört eine schon jemand anderem, zählt die neue Entscheidung."""
        for key in keys:
            self._session.merge(PersonSpelling(key=key, person_id=person_id))

    def group_spellings(self) -> dict[str, set[int]]:
        """Gemerkte Antworten für Briefe an mehrere, z. B. „Familie Mustermann“."""
        groups: dict[str, set[int]] = defaultdict(set)
        for row in self._session.scalars(select(GroupSpelling)):
            groups[row.key].add(row.person_id)
        return dict(groups)

    def remember_group(self, key: str, person_ids: set[int]) -> None:
        """Ersetzt die gemerkte Antwort. Leer: Sie ist vergessen."""
        self._session.execute(delete(GroupSpelling).where(GroupSpelling.key == key))
        self._session.add_all(GroupSpelling(key=key, person_id=person_id) for person_id in person_ids)

    # --------------------------------------------------------------- Dokumente

    def link(self, upload_id: int) -> DocumentPerson | None:
        return self._session.get(DocumentPerson, upload_id)

    def owner_ids(self, upload_id: int) -> set[int]:
        return set(self._session.scalars(select(DocumentOwner.person_id).where(DocumentOwner.upload_id == upload_id)))

    def owners(self, upload_id: int) -> list[Person]:
        """Alle, denen das Dokument gehört, alphabetisch."""
        return self.owners_by_upload([upload_id]).get(upload_id, [])

    def owners_by_upload(self, upload_ids: list[int] | None) -> dict[int, list[Person]]:
        """Personen je Upload, ``None``: zu allen. Ohne Person kein Eintrag."""
        query = select(DocumentOwner.upload_id, Person).join(Person, Person.id == DocumentOwner.person_id)
        if upload_ids is not None:
            query = query.where(DocumentOwner.upload_id.in_(upload_ids))
        owners: dict[int, list[Person]] = defaultdict(list)
        for upload_id, person in self._session.execute(query.order_by(func.lower(Person.name), Person.id)):
            owners[upload_id].append(person)
        return dict(owners)

    @staticmethod
    def _owned_by(person_ids: list[int]) -> Select[int]:
        return select(DocumentOwner.upload_id).where(DocumentOwner.person_id.in_(person_ids))

    def upload_ids(self, person_ids: list[int]) -> set[int]:
        """Alle Dokumente, die einer dieser Personen gehören."""
        return set(self._session.scalars(self._owned_by(person_ids)))

    def forget_upload(self, upload_id: int) -> None:
        for table in (DocumentPerson, DocumentOwner):
            self._session.execute(delete(table).where(table.upload_id == upload_id))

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
        person_ids: set[int],
        status: PersonLinkStatus,
        source: ChangeSource,
        mirrored: bool,
        by: ChangeSource | None = None,
        undoable: bool = True,
    ) -> None:
        """Ordnet zu, schreibt den Verlauf und merkt sie für Paperless vor. Festschreiben macht der Aufrufer."""
        current = self.owner_ids(link.upload_id)
        if current != person_ids:
            before = {
                "person_ids": sorted(current),
                "status": link.status,
                "source": link.source,
                "mirrored": link.mirrored,
            }
            self._changes.log(
                link.upload_id,
                PERSON_KEY,
                self._names(current),
                self._names(person_ids),
                by or source,
                before if undoable else None,
            )
            self._session.execute(delete(DocumentOwner).where(DocumentOwner.upload_id == link.upload_id))
            self._session.add_all(DocumentOwner(upload_id=link.upload_id, person_id=i) for i in sorted(person_ids))
        touched = link.mirrored or mirrored
        link.status, link.source, link.mirrored = status.value, source.value, mirrored
        if touched:
            self._changes.mark(link.upload_id, PERSON_KEY)

    def _names(self, person_ids: set[int]) -> str | None:
        return ", ".join(person.name for person in self.list_all() if person.id in person_ids) or None

    def document_counts(self) -> dict[int, int]:
        """Dokumente je Person, ohne abgelehnte Importe. Ein gemeinsames Dokument zählt bei jeder."""
        rows = self._session.execute(
            select(DocumentOwner.person_id, func.count())
            .join(Upload, Upload.id == DocumentOwner.upload_id)
            .where(Upload.status != UploadStatus.FAILED.value)
            .group_by(DocumentOwner.person_id)
        )
        return {row[0]: row[1] for row in rows}
