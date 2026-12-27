@AGENTS.md

## Claude Code

- Antworte auf Deutsch und kurz.
- Zum Ansehen der Oberfläche die Vorschau mit `papermind-backend` und `papermind-frontend` aus `.claude/launch.json` starten.
- Für Durchsichten `/code-review` oder den Agenten `reviewer` nutzen.

## Wo liegt was

| Was | Wo |
|---|---|
| Regeln, Befehle, Arbeitsweise | `AGENTS.md` (wird oben eingebunden) |
| Projekt-Doku (Architektur, API, Entscheidungen, Tests, Gestaltung) | `docs/` |
| Backend-Code der App (FastAPI) | `backend/app/`: `features/<thema>/` Endpunkte, Formate und Logik je Thema, `web/` Gemeinsames der Endpunkte, `paperless/` Paperless-Client, `db/` Datenbank |
| Backend-Tests | `backend/tests/` |
| Messwerkzeuge (Übersicht in `backend/tools/README.md`) | `backend/tools/messen/` Lesen A gegen B, `backend/tools/suche/` blinde Such-Auswertung |
| Such-Auswertung: Dokumente, Fragen, Läufe, Berichte (privat) | `/Users/abdullah/LokaleKI/auswertung/` |
| Messergebnisse | `backend/data/messung/` |
| Testdaten (englisch, nicht eingecheckt) | `backend/data/testsets/` (Beschreibung dort in `README.md`) |
| Lokale Datenbank | `backend/data/papermind.db` (nicht eingecheckt, nur nach Rückfrage löschen) |
| Oberfläche (React) | `frontend/src/`: `features/<thema>/` Seite, Bausteine und Aufrufe je Thema, `app/` Rahmen, `components/ui/` Grundbausteine, `lib/` Hilfsfunktionen |
| Start und Stopp | `scripts/start.sh`, `scripts/stop.sh`, `npm start` |
| Übergaben, Prompts und Pläne für KI-Sitzungen | `ki/` (Übersicht in `ki/README.md`) |
| Skills und Agenten | `.claude/skills/`, `.claude/agents/` |
| Zugangsdaten (Paperless-Token) | `backend/.env`, nie auslesen |
| Eigene Testdokumente des Nutzers (privat) | `/Users/abdullah/LokaleKI/daten/eigene/`, nur mit Erlaubnis ansehen |
| Frühere Versuche und Modelltests | `/Users/abdullah/LokaleKI/` (`PROJEKTSTAND.md` zuerst lesen) |

## Begriffe

- **Eingang**: Bereich im Backend, in dem ein Upload landet, bevor er nach Paperless geht (M2).
- **Textschicht**: Text, der schon im PDF steckt. Gegenstück zum selbst gelesenen Text.
- **Leser / Weg A / Weg B**: Weg A liest mit einer OCR-Engine (Docling mit Apple Vision), Weg B mit einem Vision-Modell
  (LM Studio). Beide werden auf denselben Testdaten gemessen.
- **Docling / DoclingDocument**: Werkzeug, das aus Seiten ein strukturiertes Dokument macht. Das Ergebnis wird als
  `DoclingDocument` gespeichert, Chunks entstehen daraus.
- **Chunk**: kleiner Textabschnitt für die Suche.
- **Prüfen**: Seite, auf der der Mensch Unsicheres entscheidet. Heute noch mit erfundenen Beispieldaten.
- **Musterbescheide**: die 4 Dokumente in Paperless (IDs 1 bis 4), nur lesen.
- **Messen**: Vergleich von Weg A und B (Felder richtig, erfundene Werte, Zeit, Anteil unsicher).
