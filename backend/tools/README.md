# Messwerkzeuge (nicht Teil der App)

| Ordner | Was wird gemessen | Daten |
|---|---|---|
| `messen/` | Lesen: Weg A (Docling + Apple Vision) gegen Weg B (Vision-Modell), Felder richtig, erfundene Werte, Zeit | öffentliche Testsets in `backend/data/testsets/`, Ergebnisse in `backend/data/messung/` |
| `suche/` | Suche: blinde Auswertung mit eigenen Dokumenten (`auswertung.py`), alter Prototyp (`prototyp.py`) | **privat** unter `/Users/abdullah/LokaleKI/auswertung/`, nie im Projekt |

Alle Werkzeuge vom Projektordner aus starten, z. B. `backend/.venv/bin/python -m backend.tools.suche.auswertung --help`.
