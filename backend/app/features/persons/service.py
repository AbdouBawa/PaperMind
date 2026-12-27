"""Ordnet Dokumente Personen zu: aus dem gelesenen Empfänger oder nach Entscheidung des Menschen (F14)."""

import threading
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import ChangeSource, DocumentPerson, Person, PersonLinkStatus
from app.db.repositories.persons import PersonRepository
from app.errors import AppError, NotFoundError, ValidationError
from app.features.persons.names import Match, Name, compare, parse_name

# Lese-Thread und Endpunkte ändern Personen gleichzeitig. Ohne Sperre entstünden sie doppelt, oder ein Dokument zeigte
# auf eine gerade gelöschte Person
assign_lock = threading.RLock()


@dataclass(frozen=True)
class LinkView:
    """Zuordnung eines Dokuments mit Namen. Bei einer Rückfrage stehen in ``candidates`` die möglichen Personen."""

    upload_id: int
    status: PersonLinkStatus
    person: Person | None
    read_name: str | None
    candidates: list[Person]
    # Unklar oder ohne Empfänger, und noch hat kein Mensch entschieden
    needs_review: bool


class PersonConflictError(AppError):
    status_code = 409
    code = "person_conflict"


class PersonHasDocumentsError(AppError):
    status_code = 409
    code = "person_has_documents"


class PersonService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._persons = PersonRepository(session)

    # --------------------------------------------------------------- Zuordnen

    def assign(self, upload_id: int, recipient: str | None, *, certain: bool, mirrored: bool = False) -> DocumentPerson:
        """Ordnet nach dem gelesenen Empfänger zu. Hat ein Mensch entschieden, bleibt es dabei.

        ``certain``: Der Name steht so im Text. Sonst entsteht daraus keine Person, der Mensch wird gefragt.
        ``mirrored``: Die Person soll gleich nach Paperless.
        """
        with assign_lock:
            link = self._persons.link(upload_id) or self._persons.new_link(upload_id, recipient)
            if link.source != ChangeSource.HUMAN.value:
                link.read_name = recipient
                person_id, status = self._decide(recipient, certain)
                if link.mirrored and not mirrored and person_id != link.person_id:
                    # Steht schon in Paperless, und ohne Schalter ändert die KI dort nichts ohne Klick
                    return link
                keep = person_id is not None and (mirrored or link.mirrored)
                self._persons.change_link(
                    link, person_id=person_id, status=status, source=ChangeSource.AI, mirrored=keep
                )
            self._session.commit()
            return link

    def _decide(self, recipient: str | None, certain: bool) -> tuple[int | None, PersonLinkStatus]:
        if not recipient or not recipient.strip():
            return None, PersonLinkStatus.MISSING
        name = parse_name(recipient)
        if name is None or not certain:
            return None, PersonLinkStatus.UNCLEAR
        known = self._persons.spellings().get(name.key)
        if known is not None:
            return known, PersonLinkStatus.ASSIGNED
        # „E. Mustermann“ könnte jeder sein: Eine Person entsteht nur aus einem ausgeschriebenen Namen
        if not name.is_complete or self._similar(name):
            return None, PersonLinkStatus.UNCLEAR
        return self._persons.create(name.display, {name.key}).id, PersonLinkStatus.ASSIGNED

    def _similar(self, name: Name) -> list[Person]:
        found = []
        for person in self._persons.list_all():
            other = parse_name(person.name)
            if other is not None and compare(name, other) is not Match.DIFFERENT:
                found.append(person)
        return found

    def candidates(self, recipient: str | None) -> list[Person]:
        """Personen, die gemeint sein könnten, für die Rückfrage unter „Prüfen“."""
        name = parse_name(recipient)
        return self._similar(name) if name is not None else []

    def choose(self, upload_id: int, person_id: int | None) -> DocumentPerson:
        """Entscheidung des Menschen.

        War es die Antwort auf eine Rückfrage, wird der ausgeschriebene Name gemerkt. Nicht gemerkt wird die Korrektur
        eines einzelnen Dokuments (sonst gingen alle Briefe an Max künftig an Erika) und nichts mit bloßer Initiale.
        """
        with assign_lock:
            link = self._persons.link(upload_id) or self._persons.new_link(upload_id, None)
            name = parse_name(link.read_name)
            answered = link.status == PersonLinkStatus.UNCLEAR.value
            if person_id is not None:
                self.get(person_id)
                if answered and name is not None and name.is_complete:
                    self._persons.remember(person_id, {name.key})
                    self._resolve_waiting(name.key, person_id)
            self._set_by_human(link, person_id)
            self._session.commit()
            return link

    def _set_by_human(self, link: DocumentPerson, person_id: int | None) -> None:
        assigned = person_id is not None
        self._persons.change_link(
            link,
            person_id=person_id,
            status=PersonLinkStatus.ASSIGNED if assigned else PersonLinkStatus.MISSING,
            source=ChangeSource.HUMAN,
            mirrored=assigned,
        )

    def undo(self, upload_id: int, before: dict[str, Any], *, by_ai: bool) -> None:
        """Stellt die Zuordnung davor wieder her. War es eine der KI, gilt das als Entscheidung des Menschen."""
        with assign_lock:
            link = self._persons.link(upload_id)
            person_id = before.get("person_id")
            if link is None or (person_id is not None and self._persons.get(person_id) is None):
                raise PersonConflictError("Diese Person gibt es nicht mehr.")
            self._persons.change_link(
                link,
                person_id=person_id,
                status=PersonLinkStatus(before["status"]),
                source=ChangeSource.HUMAN if by_ai else ChangeSource(before["source"]),
                mirrored=bool(before.get("mirrored")),
                by=ChangeSource.HUMAN,
            )
            self._session.commit()

    def confirm(self, upload_id: int) -> None:
        """Der Mensch bestätigt die Zuordnung der KI, damit steht sie auch in Paperless."""
        with assign_lock:
            link = self._persons.link(upload_id)
            if link is not None and link.person_id is not None:
                self._set_by_human(link, link.person_id)
                self._session.commit()

    def _resolve_waiting(self, key: str, person_id: int) -> None:
        """Dieselbe Schreibweise in anderen Dokumenten ist damit auch beantwortet."""
        for waiting in self._persons.unclear():
            name = parse_name(waiting.read_name)
            if name is not None and name.key == key:
                self._set_by_human(waiting, person_id)

    def describe(self, link: DocumentPerson) -> LinkView:
        unclear = link.status == PersonLinkStatus.UNCLEAR.value
        return LinkView(
            upload_id=link.upload_id,
            status=PersonLinkStatus(link.status),
            person=self._persons.get(link.person_id) if link.person_id is not None else None,
            read_name=link.read_name,
            candidates=self.candidates(link.read_name) if unclear else [],
            needs_review=link.person_id is None and link.source == ChangeSource.AI.value,
        )

    # --------------------------------------------------------------- Verwalten

    def get(self, person_id: int) -> Person:
        person = self._persons.get(person_id)
        if person is None:
            raise NotFoundError(f"Person {person_id} gibt es nicht.")
        return person

    def create(self, raw_name: str) -> Person:
        display, key = self._checked(raw_name)
        with assign_lock:
            self._ensure_free(key, None)
            person = self._persons.create(display, {key})
            self._session.commit()
            return person

    def rename(self, person_id: int, raw_name: str) -> Person:
        """Neuer Name. Die alte Schreibweise bleibt gemerkt, sonst entstünde die Person beim nächsten Brief neu."""
        display, key = self._checked(raw_name)
        with assign_lock:
            person = self.get(person_id)
            self._ensure_free(key, person_id)
            self._persons.rename(person, display, key)
            return person

    def merge(self, source_id: int, target_id: int) -> Person:
        if source_id == target_id:
            raise ValidationError("Eine Person lässt sich nicht mit sich selbst zusammenführen.")
        with assign_lock:
            source, target = self.get(source_id), self.get(target_id)
            self._persons.merge(source, target)
            return target

    def delete(self, person_id: int, replacement_id: int | None, without_person: bool) -> None:
        with assign_lock:
            self._delete(person_id, replacement_id, without_person)

    def _delete(self, person_id: int, replacement_id: int | None, without_person: bool) -> None:
        person = self.get(person_id)
        count = self._persons.document_counts().get(person_id, 0)
        if count and replacement_id is None and not without_person:
            raise PersonHasDocumentsError(
                f"„{person.name}“ hat noch {count} Dokument(e). Bitte eine andere Person wählen oder „ohne Person“ "
                "bestätigen.",
                extra={"documents": count},
            )
        if replacement_id == person_id:
            raise ValidationError("Bitte eine andere Person als Ersatz wählen.")
        if replacement_id is not None:
            self.get(replacement_id)
        self._persons.delete(person, replacement_id)

    @staticmethod
    def _checked(raw_name: str) -> tuple[str, str]:
        display = " ".join(raw_name.split())
        name = parse_name(display)
        if name is None:
            raise ValidationError("Bitte den Namen einer einzelnen Person eingeben.")
        return display, name.key

    def _ensure_free(self, key: str, own_id: int | None) -> None:
        owner = self._persons.spellings().get(key)
        if owner is not None and owner != own_id:
            raise PersonConflictError(f"Diesen Namen gibt es schon: „{self.get(owner).name}“. Bitte zusammenführen.")
