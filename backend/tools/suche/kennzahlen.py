"""Reine Rechenfunktionen der Such-Auswertung (ohne Modell, ohne Datenbank), damit sie getestet werden können."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

ARTEN = ("wortnah", "alltag", "zahl_datum", "tabelle", "ohne_antwort")


def fold(text: str) -> str:
    """Klein, ohne Akzente, ohne Leerraum: für unscharfe Vergleiche von OCR-Text."""
    t = unicodedata.normalize("NFKD", text.casefold())
    return re.sub(r"\s+", "", "".join(c for c in t if not unicodedata.combining(c)))


def beleg_im_text(beleg: str, text: str, schwelle: float = 0.85) -> bool:
    """Steht der Beleg (vom Bild abgeschrieben) ungefähr im gelesenen Text? Verträgt einzelne OCR-Fehler."""
    b, t = fold(beleg), fold(text)
    if not b:
        return False
    if b in t:
        return True
    n = len(b)
    if n > len(t):
        return SequenceMatcher(None, b, t).ratio() >= schwelle
    schritt = max(1, n // 4)
    for start in range(0, len(t) - n + 1, schritt):
        fenster = t[start : start + n + n // 5]
        m = SequenceMatcher(None, b, fenster, autojunk=False)
        if m.quick_ratio() >= schwelle and m.ratio() >= schwelle:
            return True
    return False


def erster_treffer(relevant: list[bool], k: int) -> int | None:
    """Rang (0-basiert) des ersten relevanten Treffers in den ersten k, sonst None."""
    for rang, ok in enumerate(relevant[:k]):
        if ok:
            return rang
    return None


def kennzahlen(raenge: list[int | None]) -> dict[str, float | int]:
    """Hit@1, Recall@3, Recall@5 (als Anzahl) und MRR@5 aus den Rängen des ersten Treffers je Frage."""
    n = len(raenge)
    return {
        "n": n,
        "hit1": sum(r == 0 for r in raenge),
        "recall3": sum(r is not None and r < 3 for r in raenge),
        "recall5": sum(r is not None and r < 5 for r in raenge),
        "mrr5": round(sum(1 / (r + 1) for r in raenge if r is not None and r < 5) / n, 3) if n else 0.0,
    }


def pruefe_fragen(daten: dict, seitenzahl: int) -> list[str]:
    """Fehler im Fragenkatalog eines Dokuments. Leere Liste = in Ordnung."""
    fehler = []
    fragen = daten.get("fragen")
    if not isinstance(fragen, list) or not fragen:
        return ["Feld „fragen“ fehlt oder ist leer"]
    ids = set()
    for i, f in enumerate(fragen, start=1):
        wo = f"Frage {i}"
        for feld in ("id", "art", "frage", "antwort", "seite", "beleg"):
            if feld not in f:
                fehler.append(f"{wo}: Feld „{feld}“ fehlt")
        if f.get("id") in ids:
            fehler.append(f"{wo}: ID {f.get('id')} doppelt")
        ids.add(f.get("id"))
        if f.get("art") not in ARTEN:
            fehler.append(f"{wo}: unbekannte Art {f.get('art')!r}")
        if not str(f.get("frage", "")).strip():
            fehler.append(f"{wo}: Frage leer")
        if f.get("art") == "ohne_antwort":
            if f.get("seite") is not None or f.get("beleg"):
                fehler.append(f"{wo}: ohne_antwort braucht seite null und leeren beleg")
        else:
            if not isinstance(f.get("seite"), int) or not 1 <= f["seite"] <= seitenzahl:
                fehler.append(f"{wo}: Seite {f.get('seite')!r} ungültig (1 bis {seitenzahl})")
            if not str(f.get("beleg", "")).strip() or not str(f.get("antwort", "")).strip():
                fehler.append(f"{wo}: Antwort oder Beleg leer")
    return fehler
