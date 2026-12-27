"""Dokumente mit den Angaben, die in PaperMind gelten: filtern, sortieren, gruppieren, blättern (F12).

Eine Regel für Typ, Absender und Datum: Hat PaperMind einen Wert, gilt er, sonst der aus Paperless. Die Person kennt nur
PaperMind. Paperless kann danach nicht filtern, weil dort andere Werte stehen können. Darum liefert es alle Treffer der
Textsuche, den Rest rechnet dieses Modul. So ist der angezeigte Wert immer der gefilterte.
"""

import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import Person
from app.db.repositories.persons import PersonRepository
from app.db.repositories.records import RecordRepository
from app.db.repositories.uploads import UploadRepository
from app.document_types import DOCUMENT_TYPES
from app.features.documents.lookups import CorrespondentLookup
from app.paperless.client import PaperlessClient
from app.paperless.type_registry import DocumentTypeRegistry

# Nur diese Felder werden für die Liste aus Paperless geholt (kein Volltext)
LIST_FIELDS = "id,title,document_type,correspondent,created,added,mime_type,page_count,original_file_name"


class DocumentSort(StrEnum):
    """Erlaubte Sortierungen. Ein Minus bedeutet absteigend."""

    CREATED_DESC = "-created"
    CREATED_ASC = "created"
    ADDED_DESC = "-added"
    ADDED_ASC = "added"
    TITLE_ASC = "title"
    TITLE_DESC = "-title"


class DocumentGrouping(StrEnum):
    TYPE = "type"
    PERSON = "person"
    MONTH = "month"


@dataclass(frozen=True)
class Document:
    id: int
    title: str
    document_type: str | None
    document_type_id: int | None
    correspondent: str | None
    created: date | None
    added: datetime | None
    mime_type: str | None
    page_count: int | None
    original_file_name: str | None
    upload_id: int | None
    # Alle, denen das Dokument gehört (ID und Name), alphabetisch
    owners: tuple[tuple[int, str], ...]

    @property
    def persons(self) -> list[str]:
        return [name for _, name in self.owners]


@dataclass(frozen=True)
class OwnData:
    """Was PaperMind zu einem Dokument weiß."""

    upload_id: int | None = None
    owners: tuple[tuple[int, str], ...] = ()
    document_type: str | None = None
    sender: str | None = None
    created: date | None = None


@dataclass(frozen=True)
class DocumentFilter:
    document_type: str | None = None
    person_id: int | None = None
    without_person: bool = False
    sender: str | None = None
    without_sender: bool = False
    date_from: date | None = None
    date_to: date | None = None

    def matches(self, document: Document) -> bool:
        created = document.created
        return all(
            (
                not self.document_type or _same(document.document_type, self.document_type),
                self.person_id is None or any(self.person_id == person_id for person_id, _ in document.owners),
                not self.without_person or not document.owners,
                not self.sender or _same(document.correspondent, self.sender),
                not self.without_sender or document.correspondent is None,
                self.date_from is None or (created is not None and created >= self.date_from),
                self.date_to is None or (created is not None and created <= self.date_to),
            )
        )


@dataclass(frozen=True)
class GroupOnPage:
    """Eine Gruppe, soweit sie auf der Seite liegt. ``value`` ``None``: ohne Angabe, ``count``: über alle Seiten."""

    value: str | None
    count: int
    on_page: int
    continued: bool


@dataclass(frozen=True)
class Listing:
    """``count`` zählt die Zeilen aller Seiten, ``documents`` die Dokumente.

    Beides ist nur dann verschieden, wenn nach Person gruppiert wird: Ein gemeinsames Dokument steht unter jeder.
    """

    count: int
    documents: int
    results: list[Document]
    groups: list[GroupOnPage]


@dataclass(frozen=True)
class Sender:
    name: str
    documents: int


class DocumentCatalog:
    def __init__(
        self,
        paperless: PaperlessClient,
        types: DocumentTypeRegistry,
        correspondents: CorrespondentLookup,
        session: Session,
    ) -> None:
        self._paperless = paperless
        self._types = types
        self._correspondents = correspondents
        self._session = session

    async def find(self, text: str | None = None) -> list[Document]:
        """Alle Dokumente, mit ``text`` nur die Treffer der Suche in Titel und Inhalt."""
        params = {"fields": LIST_FIELDS, **({"title_content": text.strip()} if text and text.strip() else {})}
        return await self._merge(await self._paperless.list_all_documents(params), self._own_data(None))

    async def complete(self, row: dict[str, Any]) -> Document:
        """Ein einzelnes Dokument aus Paperless, ergänzt um die Angaben aus PaperMind."""
        return (await self._merge([row], self._own_data([row["id"]])))[0]

    def _own_data(self, document_ids: list[int] | None) -> dict[int, OwnData]:
        uploads = UploadRepository(self._session).by_paperless_ids(document_ids)
        upload_ids = None if document_ids is None else [upload.id for upload in uploads.values()]
        persons, records = PersonRepository(self._session), RecordRepository(self._session)
        owners = persons.owners_by_upload(upload_ids)
        types, senders, dates = (records.values(upload_ids, key) for key in ("typ", "absender", "dokumentdatum"))
        return {
            document_id: OwnData(
                upload_id=upload.id,
                owners=_id_and_name(owners.get(upload.id, [])),
                document_type=types.get(upload.id),
                sender=senders.get(upload.id),
                created=_day(dates.get(upload.id)),
            )
            for document_id, upload in uploads.items()
        }

    async def _merge(self, rows: list[dict[str, Any]], own_data: dict[int, OwnData]) -> list[Document]:
        senders = await self._correspondents.names_for(
            {row["correspondent"] for row in rows if row.get("correspondent")}
        )
        types = {type_id: await self._types.name_for(type_id) for type_id in {row.get("document_type") for row in rows}}
        documents = []
        for row in rows:
            own = own_data.get(row["id"], OwnData())
            type_id = row.get("document_type")
            if own.document_type:
                type_id = self._types.known_ids().get(own.document_type)
            documents.append(
                Document(
                    id=row["id"],
                    title=row.get("title") or "(ohne Titel)",
                    document_type=own.document_type or types[row.get("document_type")],
                    document_type_id=type_id,
                    correspondent=own.sender or senders.get(row.get("correspondent") or 0),
                    created=own.created or _day(row.get("created")),
                    added=datetime.fromisoformat(row["added"]) if row.get("added") else None,
                    mime_type=row.get("mime_type"),
                    page_count=row.get("page_count"),
                    original_file_name=row.get("original_file_name"),
                    upload_id=own.upload_id,
                    owners=own.owners,
                )
            )
        return documents


def arrange(
    documents: Iterable[Document],
    *,
    sort: DocumentSort,
    group: DocumentGrouping | None,
    page: int,
    page_size: int,
    person_id: int | None = None,
) -> Listing:
    """Sortiert, legt gleiche Gruppen zusammen und schneidet die Seite heraus.

    ``person_id``: Es ist nach dieser Person gefiltert, dann gibt es bei „nach Person“ nur ihre Gruppe.
    """
    ordered = _sorted(documents, sort)
    total = len(ordered)
    groups = _grouped(ordered, group, newest_first=sort is not DocumentSort.CREATED_ASC) if group else []
    if group is DocumentGrouping.PERSON and person_id is not None:
        groups = [entry for entry in groups if entry[0] == person_id]
    if groups:
        ordered = [document for _, _, members in groups for document in members]
    start = (page - 1) * page_size
    spans, offset = [], 0
    for _, value, members in groups:
        on_page = min(offset + len(members), start + page_size) - max(offset, start)
        if on_page > 0:
            spans.append(GroupOnPage(value, len(members), on_page, continued=offset < start))
        offset += len(members)
    return Listing(len(ordered), total, ordered[start : start + page_size], spans)


def senders_of(documents: Iterable[Document]) -> list[Sender]:
    """Alle geltenden Absender. Groß/Klein zählt nicht, gezeigt wird die häufigste Schreibweise."""
    spellings: dict[str, Counter[str]] = defaultdict(Counter)
    for document in documents:
        if document.correspondent:
            spellings[_key(document.correspondent)][document.correspondent] += 1
    senders = [Sender(names.most_common(1)[0][0], names.total()) for names in spellings.values()]
    return sorted(senders, key=lambda sender: _alphabetic(sender.name))


def _sorted(documents: Iterable[Document], sort: DocumentSort) -> list[Document]:
    """Ohne Angabe steht immer am Ende. Bei Gleichstand zählt die ID, sonst sprängen Dokumente zwischen den Seiten."""
    field, descending = sort.value.removeprefix("-"), sort.value.startswith("-")

    def value(document: Document) -> Any:
        return _alphabetic(document.title) if field == "title" else getattr(document, field)

    items = list(documents)
    known = [document for document in items if value(document) is not None]
    known.sort(key=lambda document: (value(document), document.id), reverse=descending)
    return known + [document for document in items if value(document) is None]


def _grouped(
    documents: list[Document], group: DocumentGrouping, *, newest_first: bool
) -> list[tuple[object, str | None, list[Document]]]:
    """Gruppen mit Kennung, Name und Dokumenten. Ein Brief an mehrere steht unter jeder Person."""
    members: dict[object, list[Document]] = defaultdict(list)
    names: dict[object, str | None] = {}
    for document in documents:
        for key, name in _groups_of(document, group):
            members[key].append(document)
            names.setdefault(key, name)
    # „Ohne Angabe“ steht am Ende
    missing = members.pop(None, None)
    named = [(key, names[key], items) for key, items in members.items()]
    if group is DocumentGrouping.TYPE:
        order = {_key(name): index for index, name in enumerate(DOCUMENT_TYPES)}
        named.sort(key=lambda item: (order.get(_key(item[1] or ""), len(order)), _alphabetic(item[1] or "")))
    elif group is DocumentGrouping.PERSON:
        named.sort(key=lambda item: _alphabetic(item[1] or ""))
    else:
        named.sort(key=lambda item: item[1] or "", reverse=newest_first)
    return [*named, *([(None, None, missing)] if missing else [])]


def _groups_of(document: Document, group: DocumentGrouping) -> Sequence[tuple[object, str | None]]:
    """Woran die Gruppen erkannt werden und wie sie heißen. Der Monat steht als „2026-03“ da."""
    if group is DocumentGrouping.TYPE:
        return [((_key(document.document_type) if document.document_type else None), document.document_type)]
    if group is DocumentGrouping.PERSON:
        return document.owners or [(None, None)]
    month = document.created.isoformat()[:7] if document.created else None
    return [(month, month)]


def _id_and_name(persons: list[Person]) -> tuple[tuple[int, str], ...]:
    return tuple((person.id, person.name) for person in persons)


def _key(name: str) -> str:
    return " ".join(name.split()).casefold()


def _same(value: str | None, wanted: str) -> bool:
    return value is not None and _key(value) == _key(wanted)


def _alphabetic(text: str) -> str:
    """„Ärzte“ steht bei A, nicht hinter Z."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


def _day(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value[:10]) if value else None
    except ValueError:
        return None
