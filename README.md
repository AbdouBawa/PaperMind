# PaperMind

Eigene, zu Paperless-ngx kompatible Dokumenten-App. Uni-Projekt im Modul
„Angewandte LLMs“ (Übungsblatt 02).

**Stand: Meilenstein 1.** Oberfläche und Kernfunktion **ohne KI**: Dokument hochladen,
Dokumenttyp selbst wählen, an Paperless-ngx weitergeben, Importstatus verfolgen,
Dokumente ansehen, Aufgaben von Hand führen.

**Meilenstein 2 (KI) in Arbeit:** Neue Uploads werden im Backend gelesen (OCR mit Vision-Modell) und durchsuchbar.
Auf der Seite **Chat** lässt sich in den Dokumenten **suchen** und **fragen** (Antwort eines lokalen Sprachmodells mit Quellen).
Alles lokal über LM Studio. Alle Messergebnisse: [docs/messungen.md](docs/messungen.md).

## Voraussetzungen

- Eine laufende Paperless-ngx-Instanz mit API-Token (entwickelt gegen Version 3.4.2)
- Python 3.12 (nur damit getestet, siehe „Bekannte Einschränkungen“)
- Node.js ab Version 20 mit npm

## Start in drei Befehlen

Einmalig einrichten:

```bash
cp .env.example backend/.env        # danach PAPERLESS_API_TOKEN in backend/.env eintragen
python3.12 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements-dev.txt
npm --prefix frontend install
```

Starten mit einem Befehl (Paperless in Docker, Backend und Oberfläche):

```bash
npm start       # Beenden mit Strg+C, danach läuft Paperless weiter
npm run stop    # fährt Paperless herunter
```

Das Skript `scripts/start.sh` startet Paperless (nur `redis` und `paperless`, nicht Paperless-AI),
wartet bis es antwortet und startet dann Backend (Port 8001, mit `--reload`) und Oberfläche
(Port 5173). Es meldet, wenn Docker aus ist, `backend/.env` fehlt oder ein Port belegt ist.
Der Ordner mit der Paperless-`docker-compose.yml` steht in `PAPERLESS_DIR`
(Vorgabe `/Users/abdullah/LokaleKI/paperless`, mit `PAPERLESS_DIR=… npm start` änderbar).
Das Skript ist nur unter macOS/Linux mit `bash`, `curl` und `lsof` getestet.

Alternativ von Hand (zwei Terminals):

```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8001
```

```bash
npm --prefix frontend run dev
```

Dann im Browser **http://127.0.0.1:5173** öffnen.

Beim ersten Start legt das Backend die zwölf Dokumenttypen in Paperless an, falls sie
fehlen. Die SQLite-Datei entsteht unter `backend/data/papermind.db`.

Wer `uv` nutzt, kann die Umgebung auch so anlegen:
`uv venv --python 3.12 backend/.venv && uv pip install --python backend/.venv/bin/python -r backend/requirements-dev.txt`

## Tests

```bash
cd backend && .venv/bin/pytest
```

```bash
npm --prefix frontend test
```

58 Backend-Tests und 44 Frontend-Tests. Ausgabe und der Lauf gegen die echte Instanz
stehen in [docs/tests.md](docs/tests.md).

## Einstellungen (`backend/.env`)

| Variable | Bedeutung | Standard |
|---|---|---|
| `PAPERLESS_URL` | Adresse von Paperless | `http://localhost:8000` |
| `PAPERLESS_API_TOKEN` | API-Token, bleibt im Backend | leer |
| `MAX_UPLOAD_MB` | Höchstgröße je Datei | `50` |
| `UPLOAD_TITLE_PREFIX` | Präfix für Titel neuer Uploads, z. B. `"[PaperMind-Test] "` | leer |
| `DATABASE_URL` | Eigene Datenbank | SQLite in `backend/data/` |
| `RERANKER_MODEL` | Reranker für die Suche, leer = aus (siehe `docs/messungen.md`) | `BAAI/bge-reranker-v2-m3` |
| `LMSTUDIO_URL` | Adresse von LM Studio | `http://127.0.0.1:1234` |
| `READER_MODEL` | Vision-Modell zum Lesen | `lightonocr-3-0.8b` |
| `CHAT_MODEL` | Sprachmodell für den Chat | `qwen/qwen3.5-9b` |
| `READ_AFTER_UPLOAD` | Neue Uploads lesen und durchsuchbar machen | `true` |
| `INBOX_DIR` | Eingang für hochgeladene Dateien | `backend/data/eingang` |

`backend/.env` steht in `.gitignore` und wird nie eingecheckt.

## Aufbau

```
backend/app/     FastAPI: api/ (Endpunkte), services/ (Paperless, Prüfung), db/, schemas/
backend/tests/   pytest, Paperless mit respx simuliert
frontend/src/    React: pages/, components/, api/, hooks/, lib/
docs/            Architektur, API, Gestaltung, Entscheidungen, Testprotokoll, Testdateien
```

Der Browser spricht nur mit dem eigenen Backend unter `/api`. Das Backend hält den
Paperless-Token und reicht auch Vorschau und Download durch. Mehr dazu:

- [docs/architektur.md](docs/architektur.md)
- [docs/api.md](docs/api.md)
- [docs/design.md](docs/design.md)
- [docs/entscheidungen.md](docs/entscheidungen.md)
- [docs/tests.md](docs/tests.md)

## Was funktioniert

- **Hochladen:** Drag-and-drop oder Dateiauswahl, mehrere Dateien, Typ je Datei mit Suchfeld
  (Standard „Sonstiges“), Fortschritt, Importstatus, „Erneut versuchen“. Ablehnung bei
  falschem Format, zu großer Datei und doppelter Auswahl.
- **Dokumente:** Liste mit Thumbnail, Suche in Titel und Text, Filter nach Typ und Zeitraum,
  Sortierung, Blättern.
- **Detail:** Vorschau, Metadaten, Titel und Typ ändern (schreibt nach Paperless),
  Original herunterladen, Aufgaben zum Dokument.
- **Dashboard:** Kennzahlen aus echten Daten, Aufgaben nach Fälligkeit mit Farben,
  zuletzt hochgeladene Dateien.
- **Aufgaben:** anlegen, abhaken, löschen (eigene Datenbank).
- **Lesen nach dem Upload (M2):** Die Datei bleibt im Eingang (`backend/data/eingang/`), ein Hintergrund-Thread liest sie
  mit LightOnOCR-3 0.8B (Docling, LM Studio) und macht sie durchsuchbar. Die Upload-Seite zeigt „Wird gelesen“ und
  „Durchsuchbar“. Gemessen: eine Rechnungsseite (Bild) 24 bis 28 s, sonst etwa 13 s je Seite bei 4 Seiten parallel.
- **Suche (M2):** gemischte Suche (BGE-M3-Vektoren und Stichwörter) mit Reranker bge-reranker-v2-m3, Treffer mit
  Dokument und Seite. Etwa 1,5 s je Suche.
- **Chat (M2):** Die Frage geht an die Suche, die 5 besten Abschnitte gehen an ein lokales Sprachmodell
  (`qwen/qwen3.5-9b` in LM Studio), die Antwort nennt ihre Quellen als `[n]`. Gemessen 1 bis 2 s, die erste Frage nach dem
  Start 6 bis 12 s (Modelle laden). Steht die Antwort nicht in den Abschnitten, soll das Modell das sagen.

## Was nur Attrappe ist

- **Prüfen:** Die Seite arbeitet mit frei erfundenen Beispieldaten aus
  `frontend/src/lib/reviewSamples.ts`. Entscheidungen werden nicht gespeichert und ändern
  nichts in Paperless. „In Kalender“ zeigt nur einen Hinweis.
- **„Im Chat befragen“** auf der Detailseite: deaktivierter Knopf.
- **Zusammenfassung** auf der Detailseite: leer, kommt mit KI.
- **Tabelle `aenderungsverlauf`:** wird angelegt, aber weder beschrieben noch gelesen.
- **Helles Farbschema:** Variablen sind vorbereitet, es gibt keinen Umschalter.

## Bekannte Einschränkungen

- **KI nur für Lesen, Suche und Chat.** Typ, Absender und Fristen erkennt PaperMind noch nicht selbst,
  der Absender in der Liste stammt aus Paperless. Prüfen arbeitet weiter mit Beispieldaten.
- **Kopien im Eingang bleiben liegen:** `backend/data/eingang/` behält jede hochgeladene Datei (nicht eingecheckt,
  nicht im Zip). Private Dokumente dort bei Bedarf von Hand löschen.
- **Ältere Uploads** werden nicht von selbst gelesen. Nachlesen per `POST /api/uploads/{id}/read` (holt das Original
  aus Paperless, ändert dort nichts). Es gibt dafür noch keinen Knopf. Dokumente, die nur in Paperless liegen, bleiben
  unsichtbar. Eine vorhandene Textschicht im PDF wird nicht genutzt, jede Seite wird neu gelesen.
- **LM Studio muss laufen** (Port 1234) mit `lightonocr-3-0.8b` (lädt das Backend selbst) und `qwen/qwen3.5-9b`
  (wird beim ersten Chat geladen). Sonst meldet der Upload „Nicht durchsuchbar“ und der Chat eine Fehlermeldung.
- **Chat:** kein Verlauf (jede Frage für sich), keine Garantie gegen falsche Antworten. Fragen ohne Antwort
  erkennt die Suche nicht sicher, das entscheidet allein das Sprachmodell. Gemessen ist die Suche
  ([docs/messungen.md](docs/messungen.md)), die Antworten des Chats sind noch nicht systematisch geprüft.
- Die Stichwortsuche gibt es nur auf SQLite. BGE-M3 (ca. 2,3 GB) und der Reranker laden bei der ersten Suche.
  Einzelheiten in [docs/architektur.md](docs/architektur.md).
- **Keine Anmeldung.** Das Backend ist für den Betrieb auf dem eigenen Rechner gedacht
  (`127.0.0.1`). Nicht ins Netz stellen.
- **Nur Python 3.12 getestet.** Der Code nutzt `X | None` und `StrEnum` und läuft deshalb
  nicht mit Python 3.9. Python 3.11 sollte gehen, ist aber nicht geprüft.
- **Keine Datenbank-Migrationen.** Tabellen entstehen mit `create_all`. Bei einer
  Schemaänderung muss die SQLite-Datei gelöscht oder von Hand angepasst werden.
- Die Typliste ist fest im Code (`backend/app/document_types.py`). Typen, die es nur in
  Paperless gibt (z. B. „Bescheid“), werden angezeigt, stehen aber nicht im Filter.
- Der Zeitraumfilter bezieht sich auf das Dokumentdatum aus Paperless, nicht auf den Upload.
- „Erneut versuchen“ schickt die Datei neu. Der gescheiterte Upload bleibt als eigener
  Eintrag mit Status `fehler` stehen.
- Paperless-AI oder andere Dienste können Titel und Typ nach dem Import ändern.
  PaperMind zeigt immer den Stand aus Paperless.
- Hochgeladene Dateien liest das Backend ganz in den Arbeitsspeicher (bis zur Höchstgröße).
- Der weiche Seitenwechsel nutzt View Transitions . Browser ohne diese Funktion
  wechseln die Seite ohne Animation, sonst funktioniert alles gleich.
- Der manuelle Durchgang im Browser (Klickwege, Smartphone-Breite, Tastatur) steht noch
  aus, siehe Checkliste in [docs/tests.md](docs/tests.md).

## Docker Compose (Zusatz, ungetestet)

```bash
docker compose up --build
```

Danach http://localhost:8080. Die Dateien sind geschrieben und syntaktisch geprüft,
die Container wurden aber noch nicht gebaut und gestartet.

## Abgabe als Zip

```bash
git archive --format=zip --prefix=PaperMind/ -o PaperMind-Meilenstein1.zip HEAD
```

Das Archiv enthält nur eingecheckte Dateien, also weder `node_modules`, `.venv`, `.env`
noch die Datenbankdatei.

## Lizenz

Alle Rechte vorbehalten (Platzhalter, siehe [LICENSE](LICENSE)). Der Code ist eigenständig
entstanden, es wurde nichts aus Paperless-AI oder anderen Projekten übernommen.
Eingebundene Schriften: IBM Plex Sans und IBM Plex Mono (SIL Open Font License).
