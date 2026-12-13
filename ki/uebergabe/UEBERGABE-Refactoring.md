# Übergabe: PaperMind, Stand nach Meilenstein 1

Dieses Dokument ist für eine neue KI-Sitzung. Es fasst zusammen, was bisher passiert ist, was der
Nutzer will und was offen ist. Lies danach `AGENTS.md` (kurz) und die Skills unter `.claude/skills/`.
Antworte dem Nutzer auf Deutsch und kurz. Er achtet auf den Tokenverbrauch.

## 1. Worum es geht

- **PaperMind**: eigene Dokumenten-App, die auf einer lokalen **Paperless-ngx**-Instanz aufsetzt.
  Uni-Projekt im Modul „Angewandte LLMs“ (Prof. von Klinski), Übungsblatt 02 „Umsetzung“.
- Drei Meilensteine. **M1** (Infrastruktur und Basis ohne KI) ist umgesetzt. **M2** (KI-Integration)
  und **M3** (fertige Anwendung plus Arbeitsbericht) stehen aus.
- Aus dem Übungsblatt, was zählt:
  - M1 und M2 sind nicht benotet, müssen aber erfüllt sein. Abgabe: Code als Zip in Moodle, dazu eine
    persönliche Abnahme. Feste Ziele gibt es nicht, sie werden in der Abnahme besprochen.
  - M3 wird benotet: Anwendung 80 Punkte (Umfang, KI-Integration, Code-Qualität), Arbeitsbericht 10,
    Zusatzpunkte bis 10 (Tests und Testdokumentation, gelungene Oberfläche, Dokumentation).
  - Arbeitsbericht: etwa 10 Seiten, Titelseite, Inhaltsverzeichnis, Seitenzahlen, Schrift höchstens 14 pt,
    Bilder höchstens halbe Seite und beschriftet. Inhalte: Arbeiten, Ergebnisse mit Screenshots,
    KI-Funktionen im Detail (auch was nicht funktioniert hat), Probleme, Reflexion, Lessons Learned.
  - Verlangt sind: KI-Logik im Server (nicht im Client), API-Tokens geschützt, Tests auch dafür, wann die
    KI falsch liegt, Test-Datensätze in der Abgabe, ehrliche Doku. KI-Unterstützung beim Client ist ausdrücklich erwartet.
- Unbekannt: ob der Nutzer den M1-Code schon in Moodle hochgeladen hat und wann die Frist ist (steht in Moodle).

## 2. Stand des Repos

- Ordner `/Users/abdullah/PaperMind`, Branch `main`, privates GitHub-Repo `AbdouBawa/PaperMind` (SSH,
  `gh` ist angemeldet). 15 Commits sind gepusht (letzter: `79e9234`).
- **Nicht committet**: `.env.example` (Platzhalter beim Token entfernt), `.gitignore`, `AGENTS.md`, `CLAUDE.md`,
  `.claude/` (Skills, Agent, settings, launch.json). `CLAUDE.local.md` ist bewusst ignoriert.
- `PaperMind-Meilenstein1.zip` im Projektordner stammt vom alten Commit und ist ignoriert (`*.zip`).
  Nach dem Redesign neu erzeugen: `git archive --format=zip --prefix=PaperMind/ -o PaperMind-Meilenstein1.zip HEAD`.
- Commits: deutsche Nachrichten im Stil „Backend: …“ / „Frontend: …“, Attribution-Zeile laut Systemhinweis der Sitzung.
  Nur committen und pushen, wenn der Nutzer es sagt.

## 3. Stack und Umgebung

- Backend: Python 3.12 (venv `backend/.venv`, per `uv` angelegt, `python3.12` ist nicht im Pfad), FastAPI,
  Pydantic, httpx, SQLAlchemy mit SQLite (`backend/data/papermind.db`), pytest, respx.
- Frontend: React 19, TypeScript 7, Vite 8, Tailwind 4 (Konfiguration in `frontend/src/index.css`, keine
  tailwind.config.js), React Router, TanStack Query, Lucide, Vitest. Schrift bisher IBM Plex über `@fontsource`.
- Entwicklung: Backend `127.0.0.1:8001`, Vite `127.0.0.1:5173` mit Proxy `/api` an das Backend.
- **Paperless** läuft in Docker (OrbStack) auf `http://localhost:8000`, Version 3.4.2, API-Version 10.
  Start falls aus: `cd /Users/abdullah/LokaleKI/paperless && docker compose up -d`. **Paperless-AI**
  (Port 3000) läuft daneben und ändert Titel und Tags neuer Dokumente automatisch. Die Modelle dafür liefert
  LM Studio auf Port 1234 (relevant für M2). Projektnotizen des Nutzers: `/Users/abdullah/LokaleKI/PROJEKTSTAND.md`.
- Der Paperless-Token steht in `backend/.env` (und in `LokaleKI/paperless/.env`). **Nie auslesen, ausgeben,
  einchecken.** Geprüft: nicht im Git-Verlauf, nicht im Bundle, nicht in Logs und Antworten.
- Daten in Paperless durch mich: Bestand sind 4 Musterbescheide (IDs 1 bis 4, nicht verändern). Neu: zwölf
  Dokumenttypen (IDs 2 bis 13, „Bescheid“ mit ID 1 gehört Paperless), Testdokument ID 5 („[PaperMind-Test] testvertrag“).
  In der eigenen DB: Upload 1 (absichtlich kaputte PDF, Status `fehler`) und Upload 2 (Testvertrag, `fertig`).
- Eventuell laufen noch Backend und Dev-Server aus der alten Sitzung auf 8001 und 5173.

## 4. Was gebaut ist (M1)

- **Backend** (`backend/app`): Endpunkte `/api/health`, `/document-types`, `/uploads` (+`/config`, Liste, Detail),
  `/documents` (Liste mit Suche, Typ- und Zeitfilter, Sortierung, Seiten; Detail; PATCH; `/file`; `/thumb`),
  `/tasks` (CRUD), `/stats`. Einziger Paperless-Zugriff: `services/paperless.py`. Einheitliches Fehlerformat
  `{detail, code}`. Typen werden beim Start idempotent in Paperless angelegt. Der vom Nutzer gewählte Typ steht
  in `uploads.gewaehlter_typ` und ist in M2 die Musterlösung für die KI. Tabelle `aenderungsverlauf` ist nur angelegt.
- **Frontend** (`frontend/src`): Seiten Hochladen, Dokumente, Dokument-Detail, Dashboard, Prüfen, Chat, plus
  `components/ui.tsx` (Grundbausteine), `Layout.tsx` (Seitenleiste, untere Leiste), `states.tsx`, `TypeSelect.tsx`,
  `UploadRow.tsx`, `tasks.tsx`, `review.tsx`.
- **Attrappen**: Prüfen (erfundene Beispieldaten aus `lib/reviewSamples.ts`, nichts wird gespeichert, „In Kalender“
  zeigt nur einen Hinweis), Chat, „Im Chat befragen“, Zusammenfassung im Detail, helles Theme (Variablen vorbereitet, kein Umschalter).
- **Tests**: 58 Backend- und 44 Frontend-Tests grün. Protokoll und Checkliste: `docs/tests.md`. Echter Lauf per
  `curl` gegen Paperless ist dokumentiert (Upload, Status, Liste, Detail, Vorschau, Fehlerfälle).
- Doku: `README.md`, `docs/architektur.md`, `api.md`, `design.md` (beschreibt den **alten** Stil), `entscheidungen.md`, `tests.md`.
- `docker-compose.yml` und Dockerfiles sind geschrieben, aber **nie gebaut oder gestartet**.

## 5. Was nicht geprüft ist (ehrlich)

- Die Oberfläche wurde nur mit Textauszug von allen Seiten und **einem einzigen Screenshot** (Hochladen, Desktop)
  gesehen. Smartphone-Breite, Tastaturbedienung und das tatsächliche Aussehen der übrigen Seiten sind ungeprüft.
- Der manuelle Durchgang durch die Oberfläche (Checkliste in `docs/tests.md`, Abschnitt 4) steht aus. Der Nutzer wollte ihn selbst machen.
- Upload über den Browser wurde nie getestet, nur per `curl`. TIFF und Dateien nahe 50 MB gegen die echte Instanz ebenso wenig.
- Nur Python 3.12 getestet, der Code läuft nicht mit 3.9.
- Die PDF-Vorschau in der Detailansicht ist ein `iframe`, das in mobilen Browsern oft nichts zeigt (Link „In neuem Tab öffnen“ als Ausweg).

## 6. Bekannte Schwächen im Code (für das Refactoring)

- Es gibt weder Linter noch Formatter (weder Ruff noch ESLint). In `UploadPage.tsx` und `DocumentsPage.tsx`
  stehen `eslint-disable`-Kommentare für Regeln, die gar nicht laufen. Entweder ESLint einführen oder die Kommentare entfernen.
- `UploadPage.tsx` ist groß (Reducer, Polling, Dropzone, Ablehnungsmeldungen in einer Datei) und könnte in Hook und Komponenten zerlegt werden.
- Das Frontend wurde schnell und ohne Abstimmung gebaut. Der Nutzer mag das Aussehen **nicht** (siehe Abschnitt 7).
- Keine Datenbank-Migrationen, `create_all` genügt nur bis zur ersten Schemaänderung.
- Hochgeladene Dateien liest das Backend ganz in den Speicher (bis zur Höchstgröße).
- Fehlgeschlagene Uploads bleiben als eigener Eintrag stehen, „Erneut versuchen“ legt einen neuen an.

## 7. Was der Nutzer will

- **Funktionierende Software, richtig gemacht**, kein testgetriebenes Vorgehen und keine „sicherste Software“. Tests nur
  pragmatisch (`AGENTS.md` beschreibt das). Vitest-Tests sind ihm nicht wichtig, sie bleiben aber, solange sie grün sind.
- **Frontend komplett neu, schlicht und ruhig.** Das jetzige Design (dunkles Graphit, IBM Plex, Versalien-Beschriftungen,
  viele Linien) gefällt ihm gar nicht. Hell oder dunkel, Vorbilder und Farben sind **noch nicht geklärt**. Der Skill
  `frontend-schlicht` verlangt deshalb zuerst Fragen, dann einen Entwurf an einer Seite, dann erst das Ausrollen.
  Nicht raten, nicht alle Seiten auf einmal umbauen.
- **Ein gutes KI-Setup für die Weiterarbeit mit anderen Modellen und Agents** (er arbeitet auch mit Sonnet): kurze
  `AGENTS.md`, passende Skills, Reviewer. Es soll sich an den Empfehlungen von Anthropic und vertrauenswürdigen Quellen
  orientieren, nicht an meinem Vorwissen. Gelöscht wurde auf seinen Wunsch die Klausel „kein fremder Code“ samt „Tabu“-Ordner.
- Nächster Schritt laut Nutzer: eine **Refactoring-Sitzung**: weitere Skills recherchieren und aufbauen, das Frontend verschönern und verschlichten.

## 8. Das KI-Setup, wie es jetzt steht

- `AGENTS.md` (47 Zeilen, gemeinsame Anleitung) und `CLAUDE.md` (importiert sie per `@AGENTS.md`, 7 Zeilen).
  Grund: Claude Code liest `AGENTS.md` nur, wenn keine `CLAUDE.md` existiert.
- `.claude/skills/frontend-schlicht` (Ablauf und Regeln fürs Redesign), `.claude/skills/app-starten`,
  `.claude/agents/reviewer.md` (nur lesend, sucht Fehler, überspringt Stil), `.claude/settings.json` (Tests und Build ohne
  Nachfrage, Lesen von `backend/.env` gesperrt), `.claude/launch.json` (Vorschau-Einträge `papermind-backend` und `papermind-frontend`).
- Erkenntnisse aus der Recherche (Quellen u. a. code.claude.com Best Practices, Memory, Skills; Anthropic-Artikel „Steering
  Claude Code“; philschmid.de, addyosmani.com, aaif.io): unter 200 Zeilen, nur Nicht-Ableitbares, Prozeduren in Skills,
  harte Regeln als Deny-Regel oder Hook statt als Text, Prüfsignal und Nachweis verlangen, handgeschrieben statt generiert.
  Die Studienzahlen kamen aus Zusammenfassungen, nicht aus den Originalen.
- **Bewusst offen gelassen**: kein Stop-Hook mit Typprüfung, keine Fremd-Skills installiert oder geprüft (z. B. ein
  allgemeines Frontend-Design-Plugin von Anthropic; sein genauer Name ist ungeprüft). `.claude/` liegt auch noch im
  verworfenen Scratch-Ordner der alten Sitzung, maßgeblich ist der Stand im Projektordner.

## 9. Vorschlag für die Refactoring-Sitzung

1. `git status` ansehen, das Setup nach Rückfrage committen (inklusive `.env.example`).
2. Redesign: den Skill `frontend-schlicht` nutzen. Zuerst den Nutzer nach Vorbildern, hell oder dunkel und dem fragen, was
   stört. Dann Entwurf an Layout plus Hochladen, Screenshots in 1280 und 375 px, Freigabe, danach die übrigen Seiten.
   Danach `docs/design.md` neu schreiben.
3. Weitere Skills recherchieren (Frontend-Qualität, Review, Arbeitsbericht), Quellen prüfen und nur Sinnvolles übernehmen.
4. Optional: Linter und Formatter einführen, große Dateien zerlegen, Punkte aus Abschnitt 6.
5. Danach M2 planen: KI-Extraktion im Backend (Typ, Absender, Datum, Betrag, Fristen) gegen `gewaehlter_typ`, Prüfansicht mit
   echten Daten, Fristen als Aufgaben mit `quelle = ki`, später Kalender-Export und Chat mit Tool Use. Vor dem Bauen mit dem
   Nutzer ein kurzes Konzept abstimmen.
