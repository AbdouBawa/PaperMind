"""Namen vergleichen mit festen Regeln, ohne KI: Anrede, Groß/Klein, Reihenfolge, Umlaute, Initialen, Schreibfehler.

„Gleich“ heißt: dieselben Namensteile. Alles, was nur teilweise passt (Initiale, nur Nachname, zweiter Vorname),
ist „vielleicht“ und wird gefragt. „E. Mustermann“ könnte auch Emil sein. Briefe an mehrere: ``recipients.py``.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum

SALUTATIONS = frozenset("herr herrn frau an die den das dr prof dipl ing med jur phil rer nat mag".split())
# Damit ist nie nur einer gemeint
HOUSEHOLD = frozenset("familie familien fam eheleute eheleuten ehepaar".split())
# Wörter, an denen man erkennt, dass kein einzelner Mensch gemeint ist
NOT_A_PERSON = frozenset(
    """gmbh ag kg ohg ug gbr ev mbh co firma verein stadt amt behörde kunde kundin kunden mitglied mitglieder
    mieter mieterin eigentümer versicherte versicherter versicherten damen herren sehr geehrte geehrter und oder
    bzw mit bei praxis kanzlei c jun jr junior sen sr senior""".split()
)
# Behörden und Firmen tragen das Kennzeichen oft im Wort („Finanzamt“, „Stadtwerke“, „Rentenversicherung“)
ORGANISATION = re.compile(
    r"(?:amt|stadt|werke?|versicherung|kasse|verwaltung|schule|zentrum|verband|agentur|gesellschaft|dienst|haus)$"
)
PARTICLES = frozenset("von van der de den zu zum zur di da del la le ten ter".split())
MAX_PARTS = 6
# Straße mit Hausnummer in derselben Zeile: ab hier beginnt die Anschrift
STREET = re.compile(r"\s\S*(?:stra(?:ß|ss)e|str\.?|weg|platz|allee|gasse|ring|damm|ufer)\s*\d.*$", re.IGNORECASE)
# Ab dieser Ähnlichkeit gilt ein langer Namensteil als möglicher Lesefehler („Mustermarm“) und wird gefragt
SIMILAR_RATIO, SIMILAR_MIN_LENGTH = 0.8, 5


class Match(StrEnum):
    SAME = "gleich"
    MAYBE = "vielleicht"
    DIFFERENT = "anders"


@dataclass(frozen=True)
class Name:
    """Zerlegter Name. ``parts`` sind die vergleichbaren Teile, ``display`` ist die Schreibweise für die Oberfläche."""

    parts: tuple[str, ...]
    display: str

    @property
    def key(self) -> str:
        """Vergleichbare Form. Die Reihenfolge zählt nicht: „Mustermann Erika“ gleicht „Erika Mustermann“."""
        return " ".join(sorted(self.parts))

    @property
    def is_complete(self) -> bool:
        """Vor- und Nachname ausgeschrieben. Nur daraus entsteht von selbst eine Person."""
        return len([part for part in self.parts if len(part) > 1 and part not in PARTICLES]) > 1

    @property
    def surname(self) -> str:
        return fold(self.display.split()[-1])


def fold(text: str) -> str:
    """„Müller“ und „MUELLER“ sind derselbe Name (Bescheide schreiben oft ohne Umlaute)."""
    text = text.lower()
    for umlaut, plain in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(umlaut, plain)
    return text


def _nice(word: str) -> str:
    if len(word) == 1:
        return f"{word.upper()}."
    if word.lower() in PARTICLES:
        return word.lower()
    # „MUSTERMANN“ → „Mustermann“, „McDonald“ bleibt
    return "-".join(p.capitalize() for p in word.split("-")) if word.isupper() or word.islower() else word


def name_words(text: str) -> list[str]:
    """Wörter ohne Anrede und Titel am Anfang und ohne Geburtsnamen am Ende."""
    words = re.findall(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.split(r"\bgeb(?:\.|orene[rn]?\b)", text)[0])
    while words and words[0].lower() in SALUTATIONS:
        words.pop(0)
    return words


def without_particles(words: list[str]) -> list[str]:
    return [word for word in words if word.lower() not in PARTICLES]


def is_swapped(line: str) -> bool:
    """„Mustermann, Erika“. Nach dem Komma kann auch die Straße stehen („Erika Mustermann, Musterweg 1“)."""
    first, _, rest = line.partition(",")
    return len(without_particles(name_words(first))) == 1 and bool(name_words(rest)) and not re.search(r"\d", rest)


def _unclear_u(words: list[str]) -> bool:
    """„U.“ ist eine Initiale („Frau U. Mustermann“). „ERIKA U. MAX MUSTERMANN“ könnte auch „und“ heißen."""
    if any(word == "u" for word in words):
        return True
    place = words.index("U") if "U" in words else 0
    return place > 0 and (len(words) - place > 2 or all(word.isupper() for word in words))


def parse_name(raw: str | None) -> Name | None:
    """Zerlegt den gelesenen Empfänger. ``None``, wenn darin kein einzelner Mensch zu erkennen ist."""
    # Der Empfänger kommt manchmal mit Anschrift: nur die erste Zeile mit Namen zählt
    line = next((line for line in re.split(r"[\n;]", raw or "") if name_words(line)), "")
    name_only = STREET.sub("", line)
    first, _, rest = (part.strip() for part in name_only.partition(","))
    # „Mustermann, Erika, Musterstadt“: Der Ort gehört nicht zum Namen
    rest = rest.partition(",")[0]
    words = name_words(rest) + name_words(first) if is_swapped(name_only) else name_words(first)
    # „&“ und „+“: mehrere Menschen. Ziffern: Straße oder Kundennummer in der Zeile, das Ende des Namens wäre geraten
    if not words or len(words) > MAX_PARTS or _unclear_u(words) or re.search(r"[\d&+/]", first):
        return None
    if any(word.lower() in NOT_A_PERSON | HOUSEHOLD or ORGANISATION.search(word.lower()) for word in words):
        return None
    # „Max Mustermann Lange Straße 3“: „Lange“ könnte Name oder Straße sein. Nur Vor- und Nachname sind eindeutig
    cut_inside_name = name_only != line and not name_only.rstrip().endswith(",")
    if cut_inside_name and len(without_particles(words)) != 2:
        return None
    parts = tuple(piece for word in words for piece in fold(word).split("-"))
    return Name(parts, " ".join(_nice(word) for word in words))


def compare(a: Name, b: Name) -> Match:
    """Passt jeder Teil des kürzeren Namens zu einem eigenen Teil des längeren, könnte es dieselbe Person sein."""
    if a.key == b.key:
        return Match.SAME
    shorter, longer = sorted((a.parts, b.parts), key=len)
    left = list(longer)
    # Lange Teile zuerst, damit eine Initiale nicht den ausgeschriebenen Namen wegnimmt
    for part in sorted(shorter, key=len, reverse=True):
        partner = next((other for other in left if other == part), None) or next(
            (other for other in left if _fits(part, other)), None
        )
        if partner is None:
            return Match.DIFFERENT
        left.remove(partner)
    return Match.MAYBE


def _fits(a: str, b: str) -> bool:
    if min(len(a), len(b)) == 1:
        return a[0] == b[0]
    similar = min(len(a), len(b)) >= SIMILAR_MIN_LENGTH
    return similar and SequenceMatcher(None, a, b).ratio() >= SIMILAR_RATIO
