# PaperMind

[![Prüfung](https://github.com/AbdouBawa/PaperMind/actions/workflows/pruefung.yml/badge.svg)](https://github.com/AbdouBawa/PaperMind/actions/workflows/pruefung.yml)
[![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)

**Papierpost scannen, den Rest erledigt eine KI auf dem eigenen Rechner.** PaperMind liest Briefe, erkennt Absender, Beträge
und Fristen, macht daraus Aufgaben und beantwortet Fragen zu den Dokumenten, mit Quellenangabe. Das Archiv ist
[Paperless-ngx](https://docs.paperless-ngx.com/). Kein Dokument verlässt den Rechner.

PaperMind ist ein Uni-Projekt aus dem Modul „Angewandte LLMs“: eine vorführbare Anwendung, kein Produktivsystem.

## Funktionen

| | |
|---|---|
| **Annehmen** | Dateien hochladen (PDF, JPEG, PNG, TIFF) oder einen Scan-Ordner überwachen lassen. Gescannte Stapel werden in einzelne Dokumente getrennt. |
| **Lesen und verstehen** | Texterkennung mit einem Vision-Modell. Danach erkennt ein Sprachmodell Typ, Absender, Empfänger, Datum, Beträge, Fristen und Termine. |
| **Prüfen** | Nur was fehlt oder unsicher ist, wird gefragt, neben dem Original. Jede Änderung hat einen Verlauf und lässt sich zurücknehmen. |
| **Aufgaben und Kalender** | Aus Fristen werden Aufgaben, auch aus „innerhalb eines Monats nach Bekanntgabe“. Export als `.ics` oder Kalender-Abo. |
| **Suchen** | Stichwörter und Bedeutung in einem Feld, Treffer mit Dokument und Seite. |
| **Chat** | Fragen in eigenen Worten, die Antwort nennt ihre Quellen. Ändern kann der Chat nur etwas nach Bestätigung. |
| **Personen** | Dokumente werden den Personen im Haushalt zugeordnet, auch Briefe an mehrere. |
| **Papier wiederfinden** | PaperMind zählt mit, wo das Original liegt: „Kiste 2, Blatt 47“. |
| **Heimnetz** | Mit Passwort auch am Handy im eigenen WLAN nutzbar. |

## So funktioniert es

```mermaid
flowchart LR
    Browser["Browser<br/>React"] -- "/api" --> Backend["PaperMind-Backend<br/>FastAPI"]
    Scan["Scan-Ordner"] --> Backend
    Backend -- "REST" --> Paperless["Paperless-ngx<br/>Archiv"]
    Backend --> DB[("SQLite<br/>Angaben, Aufgaben, Suchindex")]
    Backend --> LM["LM Studio<br/>Lesen, Auswerten, Chat"]
```

Ein neues Dokument wird gelesen, bei Bedarf getrennt, ausgewertet, an Paperless übergeben und durchsuchbar gemacht. Der
Browser spricht nur mit dem eigenen Backend. Zugangsdaten und KI bleiben dort.

| Aufgabe | Werkzeug |
|---|---|
| Lesen | LightOnOCR-3 0.8B über Docling |
| Auswerten und Chat | Gemma 4 26B-A4B, in den Einstellungen austauschbar |
| Suche | BGE-M3 und SQLite-Volltext, sortiert mit bge-reranker-v2-m3 |

Warum gerade diese Modelle: [Messungen](docs/messungen.md) und [Entscheidungen](docs/entscheidungen.md).

## Schnellstart

**Voraussetzungen**

- macOS oder Linux, entwickelt auf einem Mac mit Apple Silicon und 32 GB Arbeitsspeicher (das Sprachmodell braucht etwa 16 GB)
- eine [Paperless-ngx](https://docs.paperless-ngx.com/setup/)-Instanz mit API-Token (entwickelt mit Version 3.4.2)
- [LM Studio](https://lmstudio.ai/) mit den Modellen `lightonocr-3-0.8b` und `google/gemma-4-26b-a4b`
- [uv](https://docs.astral.sh/uv/) (bringt Python 3.12 mit) und Node.js ab Version 24.15

**Einrichten**

```bash
git clone https://github.com/AbdouBawa/PaperMind.git
cd PaperMind
npm run setup                  # Python- und Node-Pakete, Git-Hooks
cp .env.example backend/.env   # danach PAPERLESS_API_TOKEN eintragen
```

Den Token zeigt Paperless im eigenen Profil an. `backend/.env` wird nie eingecheckt.

**Starten**

```bash
npm start
```

Dann **http://127.0.0.1:5174** öffnen. LM Studio lässt sich auch unter „Einstellungen → Sprachmodell“ starten. Bei der ersten
Suche lädt PaperMind einmalig die Suchmodelle aus dem Internet (allein BGE-M3 etwa 2,3 GB).

Läuft Paperless noch nicht, startet `npm start` es per Docker. Dafür muss `PAPERLESS_DIR` auf den Ordner mit der
`docker-compose.yml` von Paperless zeigen: `PAPERLESS_DIR=/pfad/zu/paperless npm start`.

Zum Ausprobieren liegen zwei erfundene Dokumente in [docs/testdaten](docs/testdaten).

## Befehle

| Befehl | Wirkung |
|---|---|
| `npm start` | startet Backend und Oberfläche im Hintergrund, Paperless bei Bedarf |
| `npm run status` | zeigt, was läuft |
| `npm run restart` | startet neu, die Modelle bleiben geladen |
| `npm stop` | beendet Backend und Oberfläche und gibt den Speicher der Modelle frei |
| `npm run check` | alle Prüfungen und Tests |

Einstellungen, Scan-Ordner, Zugriff vom Handy und Docker beschreibt die [Betriebsanleitung](docs/betrieb.md).

## Gemessen

| Was | Ergebnis |
|---|---|
| Lesen (10 echte Seiten mit 52 gesuchten Werten) | alle 52 im gelesenen Text, 14,6 s je Seite |
| Stapel trennen (24 Stellen, 2 erfundene Stapel) | 22 richtig, 2 dem Menschen vorgelegt, keine falsch |
| „Sichere“ Angaben (51 in 17 Testdokumenten) | 1 falsch |
| Chat (24 Fragen auf erfundenen Briefen) | 20 richtig, erstes Wort im Median nach 4,7 s |

Die Testsätze sind klein und zum Teil selbst geschrieben. Wie gemessen wurde und was das nicht aussagt, steht in
[docs/messungen.md](docs/messungen.md).

## Grenzen

- Die KI macht Fehler. Wichtige Fristen und Beträge am Original prüfen.
- Ein gemeinsames Passwort, keine Benutzerkonten, kein HTTPS. Nicht ins Internet stellen.
- Ausgewertet werden Dokumente, die über PaperMind ankommen, nicht der ältere Bestand in Paperless.
- Fristen berücksichtigen Wochenenden, aber keine Feiertage.

Alle bekannten Punkte: [docs/einschraenkungen.md](docs/einschraenkungen.md).

## Entwicklung

```
backend/app/     FastAPI, ein Ordner je Thema unter features/
backend/tests/   pytest, mit unechten Modellen und simuliertem Paperless
frontend/src/    React, ein Ordner je Thema unter features/
docs/            Architektur, API, Entscheidungen, Messungen
scripts/         Einrichten, Starten, Prüfen
```

`npm run check` prüft Regeln, Formatierung, Typen, Schichten, Tests und Build. Dasselbe läuft vor jedem Push und auf GitHub. Paperless
und LM Studio braucht es dafür nicht. Die Schnittstelle zeigt das laufende Backend unter http://127.0.0.1:8001/api/docs.

| Dokument | Inhalt |
|---|---|
| [Architektur](docs/architektur.md) | Aufbau, Schichten, Abläufe |
| [API](docs/api.md) | alle Endpunkte |
| [Funktionen](docs/features/README.md) | was gebaut ist und was noch offen ist |
| [Entscheidungen](docs/entscheidungen.md) | was gewählt wurde und warum |
| [Gestaltung](docs/design.md) | Aussehen und Bausteine |
| [Tests](docs/tests.md) | Testprotokoll |

## Lizenz

[MIT](LICENSE)
