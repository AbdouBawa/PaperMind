"""Ablageort des Papiers (F02): Kiste und Blattnummer je Seite, als JSON am Upload.

Je Seite steht dort ``[Kiste, Blatt]``. So bleibt der Ablageort richtig, wenn ein Stapel anders geteilt wird oder zwei
Dokumente verbunden werden: Die Seiten nehmen ihre Blattnummer mit, kein anderes Dokument verschiebt sich.
"""

import json
from collections.abc import Sequence
from itertools import groupby

Place = tuple[int, int]
# ``None`` für Seiten ohne Ablageort: Sonst rutschten beim Teilen die Blätter der übrigen
Pages = list[Place | None]


def load_places(stored: str | None) -> Pages:
    return [(entry[0], entry[1]) if entry else None for entry in json.loads(stored)] if stored else []


def known(stored: str | None) -> list[Place]:
    return sorted({place for place in load_places(stored) if place is not None})


def dump_places(places: Sequence[Place | None]) -> str | None:
    return json.dumps(places) if any(places) else None


def count_sheets(pages: int, *, duplex: bool) -> int:
    """Beidseitig gescannt liegen immer zwei Seiten auf einem Blatt, auch wenn die Rückseite leer ist."""
    return (pages + 1) // 2 if duplex else pages


def next_places(box: int, last_sheet: int, pages: int, *, duplex: bool) -> list[Place]:
    return [(box, last_sheet + 1 + (page // 2 if duplex else page)) for page in range(pages)]


def spread(box: int, first: int, last: int, pages: int) -> list[Place]:
    """Von Hand angegebener Bereich, gleichmäßig auf die Seiten verteilt."""
    sheets = last - first + 1
    count = max(pages, sheets)
    return [(box, first + page * sheets // count) for page in range(count)]


def pick(stored: str | None, pages: list[int]) -> str | None:
    """Ablageort eines Teils: die Blätter seiner Seiten (ab 1 gezählt)."""
    places = load_places(stored)
    return dump_places([places[min(page, len(places)) - 1] for page in pages]) if places else None


def join(parts: list[tuple[str | None, int]]) -> str | None:
    """Ablageort eines verbundenen Dokuments, ``parts``: je Teil Ablageort und Seitenzahl."""
    joined: Pages = []
    for stored, pages in parts:
        joined += (load_places(stored) + [None] * pages)[:pages]
    return dump_places(joined)


def without_box(stored: str | None, box: int) -> str | None:
    """Ablageort, wenn es die Kiste nicht mehr gibt. Blätter in anderen Kisten bleiben."""
    return dump_places([None if place is not None and place[0] == box else place for place in load_places(stored)])


def place_text(stored: str | None) -> str | None:
    """„Kiste 2, Blatt 47–49“. ``None``: kein Ablageort."""
    parts = []
    for box, places in groupby(known(stored), key=lambda place: place[0]):
        parts.append(f"Kiste {box}, Blatt {_ranges([sheet for _, sheet in places])}")
    return "; ".join(parts) or None


def _ranges(sheets: list[int]) -> str:
    ranges: list[list[int]] = []
    for sheet in sheets:
        if ranges and sheet == ranges[-1][1] + 1:
            ranges[-1][1] = sheet
        else:
            ranges.append([sheet, sheet])
    return ", ".join(str(first) if first == last else f"{first}–{last}" for first, last in ranges)
