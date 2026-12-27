"""Was der Chat über Dokumente weiß: filtern, nachschlagen, Quellen beschreiben. Nur lesend."""

import re
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.db.models import UploadStatus
from app.db.repositories.persons import PersonRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.features.persons.names import fold
from app.places import place_text

# Gescheitert, noch nicht getrennt, geteilt oder ersetzt: Danach zu fragen führte ins Leere
NOT_A_DOCUMENT = {
    UploadStatus.FAILED.value,
    UploadStatus.SORTING.value,
    UploadStatus.TO_SPLIT.value,
    UploadStatus.SPLIT.value,
    UploadStatus.REPLACED.value,
}


@dataclass(frozen=True)
class DocumentFilter:
    person: str | None = None
    sender: str | None = None
    doc_type: str | None = None
    first_day: date | None = None
    last_day: date | None = None

    @property
    def active(self) -> bool:
        return any((self.person, self.sender, self.doc_type, self.first_day, self.last_day))


@dataclass(frozen=True)
class DocumentInfo:
    upload_id: int
    title: str
    filename: str
    paperless_doc_id: int | None
    # Ablageort, z. B. „Kiste 2, Blatt 14“. ``None``: keiner bekannt
    place: str | None


class DocumentFinder:
    def __init__(self, session: Session) -> None:
        self._uploads = UploadRepository(session)
        self._records = RecordRepository(session)
        self._persons = PersonRepository(session)

    def info(self, upload_id: int) -> DocumentInfo | None:
        upload = self._uploads.get(upload_id)
        if upload is None or upload.status in NOT_A_DOCUMENT:
            return None
        title = self._records.values([upload_id], "titel").get(upload_id) or upload.chosen_title or upload.filename
        return DocumentInfo(upload_id, title, upload.filename, upload.paperless_doc_id, self.place(upload_id))

    def place(self, upload_id: int) -> str | None:
        """Wo das Papier liegt, z. B. „Kiste 2, Blatt 14“ (F02)."""
        upload = self._uploads.get(upload_id)
        return place_text(upload.place) if upload is not None else None

    def details(self, upload_id: int) -> dict[str, str]:
        """Angaben als „Beschriftung: Wert“. Unbestätigtes ist als unsicher gekennzeichnet."""
        details = {}
        for field in self._records.fields(upload_id):
            if value := field.value or field.proposal:
                details[field.label] = f"{value} (unsicher)" if field.open else value
        link = self._persons.link(upload_id)
        person = self._persons.get(link.person_id) if link and link.person_id is not None else None
        if person is not None:
            details["Person"] = person.name
        return details

    def matching(self, wanted: DocumentFilter) -> set[int]:
        """Dokumente, auf die alle Filter passen. Namen und Absender dürfen unvollständig sein („Telekom“)."""
        results: list[set[int]] = []
        if wanted.person:
            people = [person.id for person in self._persons.list_all() if _contains(person.name, wanted.person)]
            results.append(self._persons.upload_ids(people))
        for key, text in (("absender", wanted.sender), ("typ", wanted.doc_type)):
            if text:
                results.append({i for i, value in self._records.readings(key).items() if _contains(value, text)})
        if wanted.first_day or wanted.last_day:
            first, last = wanted.first_day or date.min, wanted.last_day or date.max
            days = {i: parse_day(value) for i, value in self._records.readings("dokumentdatum").items()}
            results.append({i for i, day in days.items() if day is not None and first <= day <= last})
        return set.intersection(*results) if results else set()


def parse_day(value: object) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _contains(value: str, wanted: str) -> bool:
    """Eines enthält alle Wörter des anderen: „Telekom“ passt zu „Telekom Deutschland“ und „Muster AG“ zu „Muster“."""
    have, want = _words(value), _words(wanted)
    if not have or not want:
        return False
    return all(word in " ".join(have) for word in want) or set(have) <= set(want)


def _words(text: str) -> list[str]:
    """Vergleichbare Wörter, ohne Rücksicht auf Groß/Klein, Umlaute und Satzzeichen."""
    return re.findall(r"\w+", fold(text))
