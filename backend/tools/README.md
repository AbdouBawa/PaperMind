# Messwerkzeuge (nicht Teil der App)

| Ordner | Was wird gemessen | Daten |
|---|---|---|
| `messen/` | Lesen: Weg A (Docling + Apple Vision) gegen Weg B (Vision-Modell), Felder richtig, erfundene Werte, Zeit | öffentliche Testsets in `backend/data/testsets/`, Ergebnisse in `backend/data/messung/` |
| `suche/` | Suche: blinde Auswertung mit eigenen Dokumenten (`auswertung.py`), alter Prototyp (`prototyp.py`) | **privat** unter `/Users/abdullah/LokaleKI/auswertung/`, nie im Projekt |
| `extraktion/` | Auswertung: Wie viele Angaben sind falsch, obwohl die KI sich sicher ist (`sicher_falsch.py`), werden Termine und Fristen erkannt (`termine.py`) | erfundene Briefe, Ergebnisse in `docs/messungen.md`, Abschnitte 8 und 9 |
| `trennen/` | Stapel trennen (`messen.py`, mit `--lesen` samt Seitenbildern): richtige, fehlende, falsche und unsichere Trennungen | erfundene Stapel (`stapel.py`), Ergebnisse in `docs/messungen.md`, Abschnitt 11 |
| `chat/` | Chat mit Werkzeugen: 24 Fragen richtig oder falsch, Zeit bis zum ersten Wort (`messen.py`) | erfundene Briefe und Aufgaben, Ergebnis in `docs/messungen.md`, Abschnitt 10 |

Alle Werkzeuge vom Projektordner aus starten, z. B. `backend/.venv/bin/python -m backend.tools.suche.auswertung --help`.
