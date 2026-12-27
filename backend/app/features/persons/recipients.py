"""Wer steht im Empfänger? Einer, mehrere („Erika und Max Mustermann“) oder ein Haushalt („Familie Mustermann“) (W05).

Feste Regeln, ohne KI. Lässt eine Schreibweise zwei Deutungen zu, ist der Name nicht ``clear``: Daraus entsteht nie eine
neue Person, der Mensch wird gefragt.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from app.features.persons.first_names import ALSO_SURNAMES, is_first_name
from app.features.persons.names import (
    HOUSEHOLD,
    PARTICLES,
    STREET,
    Name,
    fold,
    is_swapped,
    name_words,
    parse_name,
    without_particles,
)

# „u.“ nur klein: „Frau U. Mustermann“ heißt Ulrike oder Uta
AND = r"(?:(?i:und|sowie|nebst)|u\.|u|&|\+)"
CONNECTOR = re.compile(r"(?:^|\s+)(?:(?i:und|sowie|nebst)|u\.?)(?=\s|$)|\s*[&+]\s*")
# Zwischen zwei Anreden ist auch „U.“ immer ein „und“ („HERRN U. FRAU“)
COUPLE = re.compile(rf"\b(?:herrn?\s*{AND}\s*frau|frau\s*{AND}\s*herrn?)\b(?!-)", re.IGNORECASE)
HOUSEHOLD_WORD = re.compile(rf"\b(?:{'|'.join(sorted(HOUSEHOLD))})\b\.?(?!-)", re.IGNORECASE)
MR_OR_MRS = re.compile(r"\s*(?:herrn?|frau)\b(?!-)", re.IGNORECASE)
# Die Zeile geht in der nächsten weiter („Erika und“, „Herrn“)
OPEN_END = re.compile(rf"(?:\s{AND}|\b(?i:herrn?|frau))\s*$")
CONTINUES = re.compile(rf"\s*{AND}\s+")
POSTCODE = re.compile(r"\s\d{5}\b.*$")
STREET_NAME = re.compile(r"(?:stra(?:ß|ss)e|str\.?|weg|platz|allee|gasse|ring|damm|ufer)\s*$", re.IGNORECASE)
MAX_PEOPLE = 8
# „Schmidt und Partner“
COMPANY = frozenset(
    """partner partnerin söhne sohn töchter kollegen co cie gebrüder gebr rechtsanwälte notare steuerberater
    ärzte""".split()
)
# „Martin und Werner Bau“ ist ein Betrieb, kein Ehepaar. Ohne Anrede wird darum gefragt, auch bei Familie Stahl
TRADE = re.compile(
    r"""^(?:auto|bad|bäder|beratung|blumen|brot|büro|dach|druck|energie|farben|fenster|fliesen|foto|garten|gas|gemüse
    |getränke|glas|haus|heizung|holz|immobilien|kunst|lack|licht|maler|medien|metall|mode|musik|natur|obst|papier
    |pflege|planung|recht|reifen|reisen|reparatur|sanitär|schmuck|schuhe|sicherheit|sport|stahl|steuer|tore?|transporte?
    |türen|uhren|umz[uü]ge?|verkauf|wasser|wein|werbung)$
    |(?:bau|bank|technik|elektro|elektronik|optik|akustik|therapie|apotheke|bedachung|bedachungen|dächer|handel|handwerk
    |service|services|betrieb|montage|montagen|reinigung|logistik|spedition|möbel|küchen?|vertrieb|versand|systeme|design
    |consulting|erei|werkstatt|studio|salon|markt|shop|center|hof)$""",
    re.IGNORECASE | re.VERBOSE,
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
    if household is None and any(MR_OR_MRS.match(part) for part in segments if part not in named):
        if segments[0] not in named:
            # „frau u. mustermann“: Ist „u.“ eine Initiale?
            return None
        # „Max Mustermann und Frau“
        household = Household.COUPLE
    pieces = _pieces(named)
    if household is None and len(pieces) == 1:
        name = parse_name(raw)
        return Recipient((Addressee(name),)) if name is not None else None
    people = _people(pieces, household)
    if people is None:
        return None
    # Sind alle mit Namen genannt, ist „Eheleute“ nur eine Anrede
    if household is Household.COUPLE and len(people) > 1:
        household = None
    return Recipient(people, household)


def _name_lines(raw: str) -> str:
    """Die Zeilen mit Namen in einer. Ab der Anschrift zählt nichts mehr."""
    text = previous = ""
    for line in (line.strip() for line in re.split(r"[\n;]", raw)):
        if not re.search(r"[^\W\d_]", line):
            continue
        connector = CONTINUES.match(line)
        if not name_words(HOUSEHOLD_WORD.sub(" ", text)) or OPEN_END.search(text):
            text = f"{text} {line}"
        elif connector and not (
            connector.group().strip().startswith("u.") and re.search(r"\d", _without_address(line))
        ):
            text = f"{text} und {line[connector.end() :]}"
        elif not connector and _names_someone(line, previous):
            text = f"{text} und {line}"
        else:
            break
        previous = line
    return text.strip()


def _without_address(text: str) -> str:
    return POSTCODE.sub("", STREET.sub("", f" {text}")).strip()


def _names_someone(text: str, previous: str) -> bool:
    """Steht hinter einem Namen noch jemand oder schon die Anschrift? „Frau Dr. Beispiel Allee 4“ ist eine Straße."""
    bare = _without_address(text)
    words = name_words(bare)
    if not words or re.search(r"\d", bare) or STREET_NAME.search(bare):
        return False
    has_address = bare != text.strip()
    if MR_OR_MRS.match(bare):
        return len(words) > 1 or not has_address
    name = parse_name(bare)
    if name is None:
        return False
    return _same_surname(previous, name) or (is_first_name(words[0]) and not has_address)


def _same_surname(text: str, name: Name) -> bool:
    other = parse_name(text)
    return other is not None and other.is_complete and name.is_complete and other.surname == name.surname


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
    first, *rest = last.split(",")
    if is_swapped(last):
        words = name_words(rest[0])
        if is_first_name(name_words(first)[0]) and len(words) > 1 and not is_first_name(words[-1]):
            # „Erika, Max Mustermann“ sind eher zwei als „Max Mustermann Erika“
            return [*pieces, (first, False), (rest[0], False)]
        first, rest = f"{first},{rest[0]}", rest[1:]
    # Nach dem letzten Namen folgt sonst die Anschrift
    more = [part for part in rest if _names_someone(part, first)]
    return [*pieces, *((part, True) for part in (first, *more))] if more else [*pieces, (last, True)]


def _people(pieces: list[tuple[str, bool]], household: Household | None) -> tuple[Addressee, ...] | None:
    names = [parse_name(text) for text, _ in pieces]
    known = [name for name in names if name is not None]
    # Ein Teil ist kein Mensch: Dann ist es vermutlich eine Firma, nicht der Rest eine Person
    if not known or len(known) < len(names) or len(known) > MAX_PEOPLE:
        return None
    if any(word.lower() in COMPANY for name in known for word in name.display.split()):
        return None
    surname, only_reading = _shared_surname(pieces, known) if household is not Household.FAMILY else ([], False)
    people: dict[str, Addressee] = {}
    for (text, clear), name in zip(pieces, known, strict=True):
        words = name.display.split()
        titled = MR_OR_MRS.match(text) is not None
        # „Herrn Max und Frau Erika Mustermann“, aber nicht „Herr Mustermann und Frau Erika Beispiel“
        has_first_name = is_first_name(words[0]) and not (titled and fold(words[0]) in ALSO_SURNAMES)
        if len(words) == 1 and surname and (not titled or has_first_name):
            sure = only_reading and has_first_name
            person = Addressee(_with_surname(name, surname), clear and sure)
        else:
            sure = titled or is_swapped(text) or _is_plainly_a_person(name, known, couple=household is not None)
            person = Addressee(name, clear and sure)
        people.setdefault(person.name.key, person)
    return tuple(people.values())


def _is_plainly_a_person(name: Name, names: list[Name], *, couple: bool) -> bool:
    """Ohne Anrede. „Schulze Bau“ und das „Anna Maria“ in „Anna Maria und Max Mustermann“ sind es nicht."""
    words = name.display.split()
    first, last = words[0], words[-1]
    if not is_first_name(first):
        return False
    if couple:
        return True
    others = [other for other in names if other is not name]
    same = any(other.is_complete and other.surname == name.surname for other in others)
    if TRADE.search(last) or (is_first_name(last) and not same):
        return False
    return same or name is names[-1]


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
    first = names[0].display.split()
    if is_swapped(pieces[0][0]):
        # „Mustermann, Erika und Max“
        return first[len(name_words(pieces[0][0].split(",")[1])) :], False
    if len(without_particles(first)) == 2:
        # „Erika Mustermann und Max“
        return first[1:], False
    return [], False


def _with_surname(name: Name, surname: Iterable[str]) -> Name:
    parts = tuple(piece for word in surname for piece in fold(word).split("-"))
    return Name(name.parts + parts, " ".join((name.display, *surname)))
