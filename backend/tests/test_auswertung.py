"""Rechenteile der Such-Auswertung (backend/tools/suche/kennzahlen.py)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.tools.suche import kennzahlen as kz  # noqa: E402


def test_beleg_trotz_ocr_fehler_gefunden():
    text = "§ 4 Kündigung. Der Vertrag kann mit einer Frist von drei Monaten zum Monatsende gekündigt werden."
    assert kz.beleg_im_text("mit einer Frist von drei Monaten zum Monatsende", text)
    assert kz.beleg_im_text("mit einer Frlst von drei Monaten zum Monatsende", text)  # ein Lesefehler
    assert not kz.beleg_im_text("Die Probezeit beträgt sechs Monate", text)
    assert not kz.beleg_im_text("", text)


def test_kennzahlen_aus_raengen():
    m = kz.kennzahlen([0, 2, None, 4])
    assert m == {"n": 4, "hit1": 1, "recall3": 2, "recall5": 3, "mrr5": round((1 + 1 / 3 + 1 / 5) / 4, 3)}
    assert kz.erster_treffer([False, True, True], 5) == 1
    assert kz.erster_treffer([False] * 6 + [True], 5) is None


def test_fragenkatalog_wird_geprueft():
    gut = {
        "fragen": [
            {
                "id": 1,
                "art": "alltag",
                "frage": "Wie lange?",
                "antwort": "3 Monate",
                "seite": 2,
                "beleg": "drei Monate",
            },
            {"id": 2, "art": "ohne_antwort", "frage": "Gibt es Rabatt?", "antwort": "", "seite": None, "beleg": ""},
        ]
    }
    assert kz.pruefe_fragen(gut, seitenzahl=3) == []
    schlecht = {
        "fragen": [
            {"id": 1, "art": "alltag", "frage": "Wie lange?", "antwort": "3", "seite": 9, "beleg": "x"},
            {"id": 1, "art": "raten", "frage": "", "antwort": "", "seite": None, "beleg": ""},
        ]
    }
    fehler = kz.pruefe_fragen(schlecht, seitenzahl=3)
    assert any("Seite 9" in f for f in fehler)
    assert any("doppelt" in f for f in fehler)
    assert any("unbekannte Art" in f for f in fehler)
