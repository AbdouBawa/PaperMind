"""Gelesener Text seitenweise, so wie er in den Prompt geht."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PageText:
    page: int
    text: str


def pages_from_chunks(chunks: list[tuple[str, list[str], list[int]]]) -> list[PageText]:
    """Fügt Chunks (Text, Überschriften, Seiten) in Lesereihenfolge zu Seitentexten zusammen."""
    pages: dict[int, list[str]] = {}
    last_heading: str | None = None
    for text, headings, chunk_pages in chunks:
        page = chunk_pages[0] if chunk_pages else 0
        heading = " › ".join(headings) if headings else None
        lines = pages.setdefault(page, [])
        if heading and heading != last_heading and heading not in text:
            lines.append(f"## {heading}")
        last_heading = heading
        lines.append(text)
    return [PageText(p, "\n".join(lines)) for p, lines in sorted(pages.items())]


def prompt_text(pages: list[PageText], max_chars: int) -> tuple[str, bool]:
    text = "\n\n".join(f"=== Seite {p.page} ===\n{p.text}" if p.page else p.text for p in pages)
    if len(text) <= max_chars:
        return text, False
    return text[:max_chars] + "\n[… gekürzt]", True
