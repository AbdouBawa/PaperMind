"""Wer steht im Empfänger? Einer, mehrere („Erika und Max Mustermann“) oder ein Haushalt („Familie Mustermann“) (W05).

Feste Regeln, ohne KI. Lässt eine Schreibweise zwei Deutungen zu, ist der Name nicht ``clear``: Daraus entsteht nie eine
neue Person, der Mensch wird gefragt.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from app.features.persons.names import (
    HOUSEHOLD,
    PARTICLES,
    Name,
    fold,
    is_swapped,
    name_words,
    parse_name,
    without_particles,
)

AND = r"(?:und|u\.|u|&|\+)"
CONNECTOR = re.compile(r"(?:^|\s+)(?:und|u\.?)(?=\s|$)|\s*[&+]\s*", re.IGNORECASE)
COUPLE = re.compile(rf"\b(?:herrn?\s*{AND}\s*frau|frau\s*{AND}\s*herrn?)\b", re.IGNORECASE)
HOUSEHOLD_WORD = re.compile(rf"\b(?:{'|'.join(sorted(HOUSEHOLD))})\b\.?(?!-)", re.IGNORECASE)
MR_OR_MRS = re.compile(r"\s*(?:herrn?|frau)\b", re.IGNORECASE)
# Die Zeile geht in der nächsten weiter („Erika und“, „Herrn“)
OPEN_END = re.compile(rf"(?:\s{AND}|\b(?:herrn?|frau))\s*$", re.IGNORECASE)
# Die nächste Zeile nennt noch jemanden
NEXT_PERSON = re.compile(rf"\s*(?:{AND}\s+|(?=(?:herrn?|frau)\b))", re.IGNORECASE)
MAX_PEOPLE = 8
# „Schmidt und Partner“
COMPANY = frozenset(
    """partner partnerin söhne sohn töchter kollegen co cie gebrüder gebr rechtsanwälte notare steuerberater
    ärzte""".split()
)
# „Bad und Heizung Müller“ ist ein Betrieb, kein Ehepaar. Die Liste kann nur das Häufigste kennen
TRADES = frozenset(
    """auto bad bäder bau beratung blumen brot büro dach druck elektro energie farben fenster fliesen foto garten gas
    gemüse getränke glas handel handwerk haus heizung holz immobilien innenausbau küche küchen kunst lack licht maler
    medien metall möbel mode musik natur obst optik papier pflege planung recht reifen reisen reparatur sanitär
    schmuck schuhe service sicherheit sonnenschutz sport stahl steuer technik tor tore transport transporte türen
    uhren umzug umzüge verkauf vertrieb wasser wein werbung""".split()
)


class Household(StrEnum):
    FAMILY = "familie"
    COUPLE = "eheleute"


@dataclass(frozen=True)
class Addressee:
    """Ein Name im Empfänger. ``clear``: Es gibt nur eine Deutung."""

    name: Name
    clear: bool = True


@dataclass(frozen=True)
class Recipient:
    """``household``: Gemeint sind mehrere, aber nicht alle stehen mit Namen da."""

    people: tuple[Addressee, ...]
    household: Household | None = None

    @property
    def several(self) -> bool:
        return self.household is not None or len(self.people) > 1

    @property
    def key(self) -> str:
        """Vergleichbare Form. Bei mehreren enthält sie „:“ oder „+“ und gleicht darum nie einem einzelnen Namen."""
        names = "+".join(sorted(person.name.key for person in self.people))
        return f"{self.household.value}:{names}" if self.household else names

    @property
    def memorable(self) -> bool:
        """Darf die Antwort für den nächsten Brief gelten? Nie bei Initialen: „E.“ kann dann jemand anders sein."""
        names = [person.name for person in self.people]
        if self.household is None:
            return all(name.is_complete for name in names)
        return all(len(part) > 1 for name in names for part in name.parts)


def parse_recipient(raw: str | None) -> Recipient | None:
    """Zerlegt den gelesenen Empfänger. ``None``, wenn darin keine Menschen zu erkennen sind."""
    text = _name_lines(raw or "")
    household = Household.FAMILY if re.search(r"\bfam(?:ilien?)?\b(?!-)", text, re.IGNORECASE) else None
    if household is None and (COUPLE.search(text) or HOUSEHOLD_WORD.search(text)):
        household = Household.COUPLE
    segments = [part for part in CONNECTOR.split(HOUSEHOLD_WORD.sub(" ", COUPLE.sub(" ", text))) if part.strip(" ,")]
    named = [segment for segment in segments if name_words(segment)]
    if household is None and len(named) < len(segments) and any(MR_OR_MRS.match(part) for part in segments):
        # „Max Mustermann und Frau“
        household = Household.COUPLE
    pieces = _pieces(named)
    if household is None and len(pieces) == 1:
        name = parse_name(raw)
        return Recipient((Addressee(name),)) if name is not None else None
    people = _people(pieces, share_surname=household is not Household.FAMILY)
    if people is None:
        return None
    # Sind alle mit Namen genannt, ist „Eheleute“ nur eine Anrede
    if household is Household.COUPLE and len(people) > 1:
        household = None
    return Recipient(people, household)


def _name_lines(raw: str) -> str:
    """Die Zeilen mit Namen in einer. Ab der Anschrift zählt nichts mehr."""
    text = ""
    for line in re.split(r"[\n;]", raw):
        if not re.search(r"[^\W\d_]", line):
            continue
        if not name_words(HOUSEHOLD_WORD.sub(" ", text)) or OPEN_END.search(text):
            text = f"{text} {line.strip()}"
        elif NEXT_PERSON.match(line):
            text = f"{text} und {NEXT_PERSON.sub('', line, count=1).strip()}"
        else:
            break
    return text.strip()


def _pieces(segments: list[str]) -> list[tuple[str, bool]]:
    """Trennt auch an Kommas, wo dahinter noch jemand steht. Der Wahrheitswert: Es gibt nur diese Deutung."""
    if not segments:
        return []
    *others, last = segments
    pieces: list[tuple[str, bool]] = []
    ends_with_full_name = not is_swapped(last) and len(name_words(last.partition(",")[0])) > 1
    for segment in others:
        # „Erika, Max und Lena Mustermann“ sieht aus wie „Mustermann, Erika und …“
        ambiguous = is_swapped(segment)
        if ambiguous and not ends_with_full_name:
            pieces.append((segment, True))
        else:
            pieces += [(part, not ambiguous) for part in segment.split(",") if part.strip()]
    if is_swapped(last):
        return [*pieces, (last, True)]
    # Nach dem letzten Namen folgt sonst die Anschrift
    first, *rest = last.split(",")
    more = [part for part in rest if MR_OR_MRS.match(part) or _same_surname(first, part)]
    return [*pieces, *((part, True) for part in (first, *more))] if more else [*pieces, (last, True)]


def _same_surname(first: str, other: str) -> bool:
    a, b = parse_name(first), parse_name(other)
    return a is not None and b is not None and a.is_complete and b.is_complete and a.surname == b.surname


def _people(pieces: list[tuple[str, bool]], *, share_surname: bool) -> tuple[Addressee, ...] | None:
    names = [parse_name(text) for text, _ in pieces]
    known = [name for name in names if name is not None]
    # Ein Teil ist kein Mensch: Dann ist es vermutlich eine Firma, nicht der Rest eine Person
    if not known or len(known) < len(names) or len(known) > MAX_PEOPLE:
        return None
    surname, only_reading = _shared_surname(pieces, known) if share_surname else ([], False)
    people: dict[str, Addressee] = {}
    for (text, clear), name in zip(pieces, known, strict=True):
        words = name.display.split()
        if any(word.lower() in COMPANY for word in words):
            return None
        titled = MR_OR_MRS.match(text) is not None
        if len(words) == 1 and surname and not titled:
            if words[0].lower() in TRADES:
                return None
            person = Addressee(_with_surname(name, surname), clear and only_reading)
        else:
            # „Anna Maria und Max Mustermann“: Ist Maria der Nachname? Nur Anrede oder gleicher Nachname sagen es
            sure = titled or is_swapped(text) or name.surname == known[-1].surname
            person = Addressee(name, clear and sure)
        people.setdefault(person.name.key, person)
    return tuple(people.values())


def _shared_surname(pieces: list[tuple[str, bool]], names: list[Name]) -> tuple[list[str], bool]:
    """Nachname für alle, bei denen er fehlt, und ob nur diese Deutung möglich ist."""
    words = names[-1].display.split()
    if not is_swapped(pieces[-1][0]) and len(words) > 1:
        if len(without_particles(words)) == 2:
            return words[1:], True
        # „Erika und Max Müller Beispiel“: zweiter Vorname oder doppelter Nachname?
        start = len(words) - 1
        while start > 1 and words[start - 1].lower() in PARTICLES:
            start -= 1
        return words[start:], False
    if is_swapped(pieces[0][0]):
        # „Mustermann, Erika und Max“
        return names[0].display.split()[len(name_words(pieces[0][0].partition(",")[2])) :], False
    return [], False


def _with_surname(name: Name, surname: Iterable[str]) -> Name:
    parts = tuple(piece for word in surname for piece in fold(word).split("-"))
    return Name(name.parts + parts, " ".join((name.display, *surname)))
