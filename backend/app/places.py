"""Ablageort des Papiers (F02): Kiste und Blattnummer je Seite, als JSON am Upload.

Je Seite steht dort ``[Kiste, Blatt]``. So bleibt der Ablageort richtig, wenn ein Stapel anders geteilt wird oder zwei
Dokumente verbunden werden: Die Seiten nehmen ihre Blattnummer mit, kein anderes Dokument verschiebt sich.
"""

import json
from itertools import groupby

Place = tuple[int, int]


def load_places(stored: str | None) -> list[Place]:
    return [(box, sheet) for box, sheet in json.loads(stored)] if stored else []


def dump_places(places: list[Place]) -> str | None:
    return json.dumps(places) if places else None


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


def join(stored: list[str | None]) -> str | None:
    return dump_places([place for part in stored for place in load_places(part)])


def place_text(stored: str | None) -> str | None:
    """„Kiste 2, Blatt 47–49“. ``None``: kein Ablageort."""
    parts = []
    for box, places in groupby(sorted(set(load_places(stored))), key=lambda place: place[0]):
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
