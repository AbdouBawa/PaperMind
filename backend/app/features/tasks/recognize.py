"""Erkennt bei einer neuen Auswertung wieder, was schon eine Aufgabe oder ein Termin ist."""

from collections.abc import Callable, Sequence
from difflib import SequenceMatcher

# Ab hier ist es dasselbe. Gleicher Tag allein reicht (zählt 1,0), sehr ähnlicher Text allein auch
SAME = 0.6


def alike(before: object, now: str) -> float:
    """Ähnlichkeit zweier Texte von 0 bis 1."""
    return SequenceMatcher(None, str(before or "").lower(), now.lower()).ratio()


def pair_up[Known, Found](
    known: Sequence[Known], found: Sequence[Found], similarity: Callable[[Known, Found], float]
) -> dict[int, Known]:
    """Ordnet jedem Fund (nach Platz in ``found``) höchstens einen vorhandenen Eintrag zu, die ähnlichsten zuerst."""
    scores = [
        (similarity(entry, item), index, place) for index, item in enumerate(found) for place, entry in enumerate(known)
    ]
    pairs: dict[int, Known] = {}
    used: set[int] = set()
    for score, index, place in sorted(scores, key=lambda row: (-row[0], row[1], row[2])):
        if score >= SAME and index not in pairs and place not in used:
            pairs[index] = known[place]
            used.add(place)
    return pairs
