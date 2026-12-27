"""Ordnet Dokumente Personen zu: aus dem gelesenen Empfänger oder nach Entscheidung des Menschen (F14, W05)."""

import threading
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import ChangeSource, DocumentPerson, Person, PersonLinkStatus
from app.db.repositories.persons import PersonRepository
from app.errors import AppError, NotFoundError, ValidationError
from app.features.persons.names import Match, Name, compare, fold, parse_name
from app.features.persons.recipients import Recipient, parse_recipient

# Lese-Thread und Endpunkte ändern Personen gleichzeitig. Ohne Sperre entstünden sie doppelt, oder ein Dokument zeigte
# auf eine gerade gelöschte Person
assign_lock = threading.RLock()


@dataclass(frozen=True)
class LinkView:
    """Zuordnung eines Dokuments mit Namen. Bei einer Rückfrage stehen in ``candidates`` die möglichen Personen.

    ``several``: Der Brief geht an mehrere. ``preselected`` sind die Kandidaten, die sehr wahrscheinlich gemeint sind.
    ``remembered``: Die Antwort gilt auch für spätere Briefe mit dieser Schreibweise.
    """

    upload_id: int
    status: PersonLinkStatus
    persons: list[Person]
    read_name: str | None
    candidates: list[Person]
    preselected: list[int]
    several: bool
    remembered: bool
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
                known, new, status = self._decide(recipient, certain)
                if link.mirrored and not mirrored and (new or known != self._persons.owner_ids(upload_id)):
                    # Steht schon in Paperless, und ohne Schalter ändert die KI dort nichts ohne Klick. Darum entsteht
                    # auch niemand neu
                    return link
                link.read_name = recipient
                person_ids = known | {self._persons.create(name.display, {name.key}).id for name in new}
                keep = bool(person_ids) and (mirrored or link.mirrored)
                self._persons.change_link(
                    link, person_ids=person_ids, status=status, source=ChangeSource.AI, mirrored=keep
                )
            self._session.commit()
            return link

    def _decide(self, raw: str | None, certain: bool) -> tuple[set[int], list[Name], PersonLinkStatus]:
        """Bekannte Personen, neue Namen und Stand. Alle oder keiner: Ist auch nur ein Name unklar, wird gefragt."""
        if not raw or not raw.strip():
            return set(), [], PersonLinkStatus.MISSING
        recipient = parse_recipient(raw)
        found = self._find(recipient) if recipient is not None and certain else None
        if found is None:
            return set(), [], PersonLinkStatus.UNCLEAR
        return *found, PersonLinkStatus.ASSIGNED

    def _find(self, recipient: Recipient) -> tuple[set[int], list[Name]] | None:
        """Bekannte Personen und Namen, aus denen eine neue entsteht. ``None``: Der Mensch muss entscheiden."""
        if recipient.several and (answer := self._persons.group_spellings().get(recipient.key)):
            return answer, []
        if recipient.household is not None:
            return None
        spellings = self._persons.spellings()
        known: set[int] = set()
        new: list[Name] = []
        for person in recipient.people:
            owner = spellings.get(person.name.key)
            # „E. Mustermann“ könnte jeder sein. Im Brief an mehrere zählt auch eine Person nicht, die genau so heißt
            if owner is not None and (person.name.is_complete or not recipient.several):
                known.add(owner)
            elif not person.name.is_complete or self._similar(person.name):
                return None
            else:
                new.append(person.name)
        # Ist die Schreibweise nicht eindeutig, zählt sie nur, wenn es alle schon gibt
        if new and not all(person.clear for person in recipient.people):
            return None
        if recipient.several and any(self._starts_with_surname(name) for name in new):
            return None
        return known, new

    def _people(self) -> list[tuple[Person, Name]]:
        parsed = ((person, parse_name(person.name)) for person in self._persons.list_all())
        return [(person, name) for person, name in parsed if name is not None]

    def _similar(self, name: Name) -> list[Person]:
        return [person for person, other in self._people() if compare(name, other) is not Match.DIFFERENT]

    def _starts_with_surname(self, name: Name) -> bool:
        """„Mustermann und Max Beispiel“ ergäbe sonst „Mustermann Beispiel“."""
        return fold(name.display.split()[0]) in {other.surname for _, other in self._people()}

    def _candidates(self, recipient: Recipient | None) -> tuple[list[Person], list[int]]:
        """Wer gemeint sein könnte, und wer davon vorausgewählt ist, für die Rückfrage unter „Prüfen“."""
        if recipient is None:
            return [], []
        names = [person.name for person in recipient.people]
        surnames = {name.surname for name in names}
        candidates, preselected = [], []
        for person, other in self._people():
            matches = {compare(name, other) for name in names}
            likely = other.surname in surnames if recipient.household else Match.SAME in matches
            if likely:
                preselected.append(person.id)
            if likely or matches != {Match.DIFFERENT}:
                candidates.append(person)
        return candidates, preselected

    def choose(self, upload_id: int, person_ids: set[int], new_name: str | None = None) -> DocumentPerson:
        """Entscheidung des Menschen: Diesen Personen gehört das Dokument, leer heißt „ohne Person“.

        War es die Antwort auf eine Rückfrage, wird der ausgeschriebene Name gemerkt. Nicht gemerkt wird die Korrektur
        eines einzelnen Dokuments (sonst gingen alle Briefe an Max künftig an Erika) und nichts mit bloßer Initiale.
        """
        with assign_lock:
            for person_id in person_ids:
                self.get(person_id)
            if new_name is not None:
                person_ids = person_ids | {self.create(new_name).id}
            link = self._persons.link(upload_id) or self._persons.new_link(upload_id, None)
            if person_ids and link.status == PersonLinkStatus.UNCLEAR.value:
                self._learn(link.read_name, person_ids)
            self._set_by_human(link, person_ids)
            self._session.commit()
            return link

    def _learn(self, read_name: str | None, person_ids: set[int]) -> None:
        """Merkt die Antwort. Dieselbe Schreibweise in anderen Dokumenten ist damit auch beantwortet."""
        recipient = parse_recipient(read_name)
        if recipient is None or not recipient.memorable:
            return
        if recipient.several:
            self._persons.remember_group(recipient.key, person_ids)
        elif len(person_ids) == 1:
            self._persons.remember(next(iter(person_ids)), {recipient.key})
        else:
            # Ein einzelner Name gehört immer zu genau einer Person
            return
        for waiting in self._persons.unclear():
            other = parse_recipient(waiting.read_name)
            if other is not None and other.key == recipient.key:
                self._set_by_human(waiting, person_ids)

    def _set_by_human(self, link: DocumentPerson, person_ids: set[int]) -> None:
        assigned = bool(person_ids)
        self._persons.change_link(
            link,
            person_ids=person_ids,
            status=PersonLinkStatus.ASSIGNED if assigned else PersonLinkStatus.MISSING,
            source=ChangeSource.HUMAN,
            mirrored=assigned,
        )

    def undo(self, upload_id: int, before: dict[str, Any], *, by_ai: bool) -> None:
        """Stellt die Zuordnung davor wieder her. War es eine der KI, gilt das als Entscheidung des Menschen."""
        with assign_lock:
            link = self._persons.link(upload_id)
            # Vor W05 stand im Verlauf genau eine Person
            stored = before["person_ids"] if "person_ids" in before else [before.get("person_id")]
            person_ids = {int(person_id) for person_id in stored if person_id is not None}
            if link is None or any(self._persons.get(person_id) is None for person_id in person_ids):
                raise PersonConflictError("Diese Person gibt es nicht mehr.")
            self._persons.change_link(
                link,
                person_ids=person_ids,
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
            person_ids = self._persons.owner_ids(upload_id)
            if link is not None and person_ids:
                self._set_by_human(link, person_ids)
                self._session.commit()

    def describe(self, link: DocumentPerson) -> LinkView:
        recipient = parse_recipient(link.read_name) if link.status == PersonLinkStatus.UNCLEAR.value else None
        candidates, preselected = self._candidates(recipient)
        return LinkView(
            upload_id=link.upload_id,
            status=PersonLinkStatus(link.status),
            persons=self._persons.owners(link.upload_id),
            read_name=link.read_name,
            candidates=candidates,
            preselected=preselected,
            several=recipient is not None and recipient.several,
            remembered=recipient is not None and recipient.memorable,
            needs_review=link.status != PersonLinkStatus.ASSIGNED.value and link.source == ChangeSource.AI.value,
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
        # Mit Komma ließen sich mehrere Namen in Paperless nicht mehr auseinanderhalten
        return name.display if "," in display else display, name.key

    def _ensure_free(self, key: str, own_id: int | None) -> None:
        owner = self._persons.spellings().get(key)
        if owner is not None and owner != own_id:
            raise PersonConflictError(f"Diesen Namen gibt es schon: „{self.get(owner).name}“. Bitte zusammenführen.")
