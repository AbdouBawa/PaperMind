# PaperMind

Eigene, zu Paperless-ngx kompatible Dokumenten-App. Uni-Projekt im Modul
„Angewandte LLMs“ (Übungsblatt 02).

**Meilenstein 1 (ohne KI):** Dokument hochladen, Dokumenttyp selbst wählen, an Paperless-ngx weitergeben,
Importstatus verfolgen, Dokumente ansehen, Aufgaben führen.

**Stand: Meilenstein 2 (KI im Backend).** Neue Uploads werden gelesen (OCR mit Vision-Modell) und durchsuchbar.
Danach erkennt ein lokales Sprachmodell **Typ, Absender, Datum, Beträge und Fristen**; die Seite **Prüfen** zeigt diese
Vorschläge neben dem Original. Oben auf jeder Seite lässt sich in den Dokumenten **suchen**, auf der Seite **Chat** **fragen** (Antwort mit
Quellen). Alles lokal über LM Studio, kein Cloud-Dienst. Messergebnisse: [docs/messungen.md](docs/messungen.md).

## Voraussetzungen

- Eine laufende Paperless-ngx-Instanz mit API-Token (entwickelt gegen Version 3.4.2)
- Python 3.12 (nur damit getestet, siehe „Bekannte Einschränkungen“)
- Node.js ab Version 24.15 mit npm (entwickelt und auf GitHub geprüft mit Version 26)
- [uv](https://docs.astral.sh/uv/) für die Python-Pakete

## Start

Einmalig einrichten:

```bash
cp .env.example backend/.env        # danach PAPERLESS_API_TOKEN in backend/.env eintragen
npm run setup                      # Python- und Node-Pakete, Git-Hooks (braucht uv)
```

Starten mit einem Befehl (Paperless in Docker, Backend und Oberfläche im Hintergrund):

```bash
npm start           # startet alles, das Terminal bleibt frei
npm run restart     # Backend und Oberfläche neu starten (Modelle bleiben geladen)
npm stop            # wirft die Modelle in LM Studio aus, beendet Backend und Oberfläche (Paperless bleibt an)
npm run stop -- keep # beendet, lässt die Modelle aber geladen
npm run stop -- all # beendet zusätzlich Paperless
npm run status      # zeigt, was läuft
npm start -- heimnetz # zusätzlich im eigenen WLAN erreichbar, siehe „Am Handy im Heimnetz“
```

Das Skript `scripts/papermind.sh` startet Paperless (nur `redis` und `paperless`, nicht Paperless-AI),
wartet bis es antwortet und startet dann Backend (Port 8001, mit `--reload`) und Oberfläche
(Port 5174; 5173 gehört einer anderen App). Beendet werden nur Prozesse, die das Skript selbst gestartet hat
(Prozessnummern und Logs in `.run/`, nicht eingecheckt). Läuft auf einem Port schon ein fremder Prozess, meldet
es das und beendet ihn nicht. Es meldet auch, wenn Docker aus ist oder `backend/.env` fehlt.
LM Studio startet man selbst oder mit dem Knopf unter „Einstellungen → Sprachmodell“.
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

Dann im Browser **http://127.0.0.1:5174** öffnen.

Beim ersten Start legt das Backend die zwölf Dokumenttypen in Paperless an, falls sie
fehlen. Die SQLite-Datei entsteht unter `backend/data/papermind.db`.

## Am Handy im Heimnetz

Von selbst ist PaperMind nur auf diesem Rechner erreichbar, ohne Anmeldung. Fürs eigene WLAN braucht es ein Passwort:

```bash
npm run passwort                 # fragt das Passwort ab (mindestens 8 Zeichen), gilt sofort
npm run restart -- heimnetz      # oder npm start -- heimnetz, wenn noch nichts läuft
```

Das Skript baut die Oberfläche und nennt danach die Adresse fürs Handy (`http://<IP dieses Rechners>:8001`). Fragt macOS, ob
Python eingehende Verbindungen annehmen darf: erlauben. `npm run restart` ohne Zusatz nimmt die Freigabe zurück.

- **Ein Passwort für alle.** Es gilt danach auch auf diesem Rechner. Jedes Gerät bleibt 30 Tage angemeldet oder bis zum
  Abmelden („Einstellungen“). Nach 5 falschen Versuchen ist das Anmelden für alle 60 Sekunden gesperrt.
- **Passwort vergessen oder ändern:** `npm run passwort` noch einmal ausführen. Alle Geräte müssen sich neu anmelden.
  `npm run passwort -- entfernen` schaltet die Anmeldung wieder ab.
- **Ohne HTTPS:** Wer im selben WLAN mitliest, kann das Passwort und die Dokumente sehen. Nur im eigenen, verschlüsselten
  WLAN nutzen, kein Passwort nehmen, das auch woanders gilt, und keinen Port am Router ins Internet öffnen.
- **Ohne Passwort bleibt alles zu:** Das Skript gibt dann nichts frei. Startet jemand `uvicorn` von Hand mit
  `--host 0.0.0.0`, lehnt das Backend jede Anfrage ab, die nicht von diesem Rechner kommt.
- **Die Oberfläche auf Port 5174 bleibt auf diesem Rechner.** Der Entwicklungsserver leitet Anfragen weiter, das Backend
  sähe dann nur noch diesen Rechner als Absender. Darum startet er nicht mit `--host`. Im Heimnetz liefert das Backend die
  gebaute Oberfläche selbst aus. Einen anderen Vermittler (Proxy) davor nur mit gesetztem Passwort betreiben.

## Prüfungen und Tests

```bash
npm run check
```

Prüft in etwa 10 Sekunden alles: Regeln (oxlint, Ruff), Formatierung, Typen (tsc, mypy), Schichten des Backends
(import-linter), Backend- und Frontend-Tests und den Build. Die Tests nutzen unechte Modelle und ein simuliertes
Paperless. Dasselbe Skript läuft vor jedem Commit (ohne Tests) und Push und danach auf GitHub. Der Lauf gegen die echte
Instanz steht in [docs/tests.md](docs/tests.md).

## Einstellungen (`backend/.env`)

| Variable | Bedeutung | Standard |
|---|---|---|
| `PAPERLESS_URL` | Adresse von Paperless | `http://localhost:8000` |
| `PAPERLESS_API_TOKEN` | API-Token, bleibt im Backend | leer |
| `MAX_UPLOAD_MB` | Höchstgröße je Datei | `50` |
| `UPLOAD_TITLE_PREFIX` | Präfix für Titel neuer Uploads, z. B. `"[PaperMind-Test] "` | leer |
| `SCAN_FOLDER` | Ordner, aus dem PaperMind neue Scans von selbst annimmt (vollständiger Pfad, siehe „Scan-Ordner einrichten“). Leer = aus | leer |
| `SCAN_DUPLEX` | `true`, wenn der Scanner Vorder- und Rückseite liefert: Zwei Seiten zählen dann als ein Blatt in der Kiste. Der Scanner darf leere Seiten nicht weglassen | `false` |
| `DATABASE_URL` | Eigene Datenbank | SQLite in `backend/data/` |
| `PAPERLESS_AUTO_WRITE` | Sichere Angaben der KI ohne Klick in Paperless eintragen. Vorher [die Fehlerquote](docs/messungen.md) lesen | `false` |
| `RERANKER_MODEL` | Reranker für die Suche, leer = aus (siehe `docs/messungen.md`) | `BAAI/bge-reranker-v2-m3` |
| `LMSTUDIO_URL` | Adresse von LM Studio | `http://127.0.0.1:1234` |
| `READER_MODEL` | Vision-Modell zum Lesen | `lightonocr-3-0.8b` |
| `CHAT_MODEL` | Sprachmodell für den Chat | `google/gemma-4-26b-a4b` |
| `CHAT_TOP_K` | So viele gefundene Abschnitte bekommt der Chat (1 bis 20) | `5` |
| `EXTRACTION_MODEL` | Sprachmodell für die Auswertung (Typ, Felder, Fristen) | `google/gemma-4-26b-a4b` |
| `EXTRACT_AFTER_READ` | Nach dem Lesen automatisch auswerten | `true` |
| `EXTRACTION_MAX_CHARS` | Höchstens so viel gelesener Text geht in die Auswertung | `36000` |
| `READ_AFTER_UPLOAD` | Neue Uploads lesen und durchsuchbar machen | `true` |
| `INBOX_DIR` | Eingang für hochgeladene Dateien | `backend/data/eingang` |
| `FRONTEND_DIST` | Gebaute Oberfläche, die das Backend selbst ausliefert | `frontend/dist` |

`backend/.env` steht in `.gitignore` und wird nie eingecheckt.

## Scan-Ordner einrichten

Was in diesem Ordner landet, liest, benennt und sortiert PaperMind ohne Klick. Fertige Dateien wandern in den Unterordner
`erledigt`, unbrauchbare nach `fehler`. Gelöscht wird nichts. Unterordner beachtet PaperMind nicht.

1. Einen eigenen Ordner anlegen, z. B. `/Users/name/Scans`, und als `SCAN_FOLDER` in `backend/.env` eintragen. **Nicht den
   `consume`-Ordner von Paperless**, sonst greifen beide nach derselben Datei. Backend neu starten.
2. Ordner freigeben: Systemeinstellungen → Allgemein → Teilen → Dateifreigabe → Info-Knopf. Ordner hinzufügen, dem Benutzer für
   den Scanner „Lesen & Schreiben“ geben und unter „Optionen“ SMB für ihn einschalten.
3. **Scanner:** Im Menü „Scan an Netzwerkordner“ (SMB) den Pfad `smb://<name-des-macs>.local/Scans` und den Benutzer
   eintragen, Format PDF.
   **iPhone:** „Dateien“ → ••• → „Mit Server verbinden“ → `smb://<name-des-macs>.local`, dort „Dokumente scannen“.
   **Android:** eine Scan-App, die in SMB-Ordner speichert.

Der Mac muss an und im selben Netz sein. **Paperless-AI ausgeschaltet lassen**, sonst ändern zwei KIs dieselben Titel und
Schlagwörter (`npm start` startet es nicht mit). Die Anleitung ist nicht mit einem echten Scanner geprüft.

## Aufbau

```
backend/app/     FastAPI: features/ (ein Ordner je Thema), web/, paperless/, db/
backend/tests/   pytest, Paperless mit respx simuliert
frontend/src/    React: app/, features/ (ein Ordner je Thema), components/ui/, hooks/, lib/
docs/            Architektur, API, Gestaltung, Entscheidungen, Testprotokoll, Testdateien
```

Der Browser spricht nur mit dem eigenen Backend unter `/api`. Das Backend hält den
Paperless-Token und reicht auch Vorschau und Download durch. Mehr dazu:

- [docs/features/](docs/features/README.md): was die App können soll und was davon fertig ist
- [docs/architektur.md](docs/architektur.md)
- [docs/api.md](docs/api.md)
- [docs/design.md](docs/design.md)
- [docs/entscheidungen.md](docs/entscheidungen.md)
- [docs/tests.md](docs/tests.md)

## Was funktioniert

- **Hochladen:** Drag-and-drop oder Dateiauswahl, mehrere Dateien, Typ je Datei wählbar
  (sonst entscheidet die KI), Fortschritt, Importstatus, „Erneut versuchen“. Ablehnung bei
  falschem Format, zu großer Datei und doppelter Auswahl.
- **Scan-Ordner:** Neue PDFs und Bilder kommen ohne Klick in die App. Dieselbe Datei zweimal ergibt ein Dokument. Ist
  Paperless oder LM Studio aus, wartet die Datei und wird später von selbst verarbeitet. Die Übersicht zeigt den Stand.
- **Stapel trennen:** Aus einem gescannten Stapel werden einzelne Dokumente. Ist PaperMind unsicher, liegen die Seiten
  unter „Prüfen“ mit der Frage „Ein Dokument oder mehrere?“. Bei mehreren zeigt ein Kasten je Dokument die Einteilung. Auch Abgelegtes lässt sich teilen
  oder verbinden, das alte Dokument heißt in Paperless dann `[ersetzt] …`.
- **Kisten:** In den Einstellungen eine Kiste anlegen, danach zählt PaperMind die Blätter mit. „Kiste 2, Blatt 47–49“ steht am
  Dokument, an der Aufgabe und in den Quellen des Chats und lässt sich von Hand ändern oder entfernen.
  Welche Kiste gerade gefüllt wird, wählt man in den Einstellungen. Dort lassen sich Kisten auch löschen.
- **Personen:** Ein Klick auf den Namen in den Einstellungen zeigt alle Dokumente dieser Person.
- **Dokumente:** Liste mit Thumbnail, Suche in Titel und Text, Filter nach Person, Absender (auch
  „ohne Angabe“), Typ und Zeitraum, Sortierung, Gruppen nach Typ, Person oder Monat, Blättern. Am Handy liegen die Filter
  hinter einem Knopf.
- **Detail:** Vorschau, Metadaten, Titel und Typ ändern (schreibt nach Paperless),
  Original herunterladen, Aufgaben zum Dokument.
- **Übersicht:** Aufgaben nach Fälligkeit mit Farben, was gerade gelesen wird, neu angekommene Dateien, Kennzahlen.
- **Aufbau:** fünf Reiter (Übersicht, Dokumente, Prüfen mit Zahl, Kalender, Chat), „Hochladen“ und Einstellungen
  (Modellwahl) stehen auf jeder Seite im Kopf, dazu die Suche und ob Paperless und die KI laufen.
- **Suche:** ein Feld für alles. Oben stehen Dokumente mit dem Begriff in Titel oder Text, darunter passende Stellen nach
  Bedeutung. Von dort geht es mit derselben Frage in den Chat.
- **Prüfen:** „Alles stimmt“ übernimmt alle Vorschläge zu einem Dokument auf einmal. Fehlendes und Widersprüche bleiben offen.
- **Kalender:** Aufgaben, erkannte und eigene Termine als Monat, Woche oder Liste, jeder Eintrag lässt sich bearbeiten und
  löschen. „Exportieren“ zeigt einen Abo-Link (Apple Kalender, nur wo PaperMind erreichbar ist) und die `.ics`-Datei.
- **Aufgaben:** Jede erkannte Frist wird von selbst eine Aufgabe. Berechnete, vergangene und datumslose sind mit „Bitte
  prüfen“ und dem Rechenweg markiert. Anlegen, bearbeiten, abhaken und löschen geht in der Liste (eigene Datenbank).
- **Lesen nach dem Upload (M2):** Die Datei bleibt im Eingang (`backend/data/eingang/`), ein Hintergrund-Thread liest sie
  mit LightOnOCR-3 0.8B (Docling, LM Studio) und macht sie durchsuchbar. Die Upload-Seite zeigt „Wird gelesen“ und
  „Durchsuchbar“. Gemessen: eine Rechnungsseite (Bild) 24 bis 28 s, sonst etwa 13 s je Seite bei 4 Seiten parallel.
- **Suche (M2):** gemischte Suche (BGE-M3-Vektoren und Stichwörter) mit Reranker bge-reranker-v2-m3, Treffer mit
  Dokument und Seite. Etwa 1,5 s je Suche.
- **Chat (F10):** beantwortet Fragen zu Dokumenten und Aufgaben mit Gemma 4 26B-A4B in LM Studio. Das Modell wählt
  Werkzeuge (suchen, Aufgaben auflisten, nachschlagen), die Antwort erscheint fortlaufend und nennt Quellen als `[n]`.
  Aufgaben kommen als Liste direkt aus der Datenbank. Abhaken schlägt der Chat nur vor, erst „Bestätigen“ ändert etwas.
  „Im Chat befragen“ am Dokument beschränkt ihn auf dieses Dokument. Gemessen 20 von 24 Fragen richtig, danach die vier
  falschen behoben; erstes Wort im Median nach 4,7 s, bei der ersten Frage nach dem Start 13 bis 20 s.
- **KI-Auswertung (M2):** Nach dem Lesen erkennt Gemma den Typ (feste Liste mit 12 Typen) und die Felder. Datum und Betrag
  rechnet der Code um, jeder Wert wird im gelesenen Text gesucht (belegt = „sicher“). Relative Fristen („innerhalb eines
  Monats nach Bekanntgabe“) rechnet der Code aus. Ungültige Antworten werden als Fehler gemeldet, nicht still repariert.
  Gemessen: 28 von 34 auf vier Musterbescheiden, 9 bis 75 s je Dokument. Die Upload-Zeile zeigt „Wird ausgewertet“ und
  „Ausgewertet“.
- **Prüfen:** zeigt nur Dokumente, bei denen Typ, Absender, Datum oder Person fehlt oder unsicher ist, neben dem Original.
  Jede Entscheidung gilt sofort und wird in Paperless eingetragen, auch wenn Paperless gerade aus ist (dann später).
- **Angaben am Dokument:** alle erkannten Angaben mit Herkunft (KI oder du), direkt korrigierbar, Verlauf mit „Zurücknehmen“.
- **Personen:** entstehen aus dem Empfänger. Verwalten unter „Einstellungen“, Rückfragen unter „Prüfen“. Ein Brief an
  „Erika und Max Mustermann“ gehört beiden, bei „Familie Mustermann“ fragt PaperMind einmal und merkt sich die Antwort.
- **Zugriff im Heimnetz:** mit einem Passwort, siehe „Am Handy im Heimnetz“. Am echten Handy noch nicht geprüft.
- **Fehlerbehandlung:** LM Studio aus, ungültige KI-Antwort, Modell ohne Internet, von Paperless abgelehnter Import und
  Neustart mitten in der Arbeit enden mit einer deutschen Meldung, nie mit einem hängenden Stand (siehe `docs/architektur.md`).

## Was nur Attrappe ist

- **„Sicher“ und „unsicher“** folgen einer festen Regel (im Text belegt oder nicht), keiner echten Wahrscheinlichkeit.
- **Helles Farbschema:** Variablen sind vorbereitet, es gibt keinen Umschalter.

## Bekannte Einschränkungen

- **Chat:** Der Verlauf ist nach dem Neuladen weg. Befragen lassen sich nur Dokumente, die
  PaperMind selbst gelesen hat. Abhaken erkennt der Chat an festen Wörtern wie „abhaken“, „erledigt“, „bezahlt“.
- **Die Modellwahl aus den Einstellungen bleibt gespeichert** und geht dann vor `CHAT_MODEL` und `EXTRACTION_MODEL`. Ist das Modell in LM Studio gelöscht, wählt man dort ein anderes. Auswerfen (Knopf, `npm stop`, Leerlauf) entlädt auch das Lese-Modell; LM Studio lädt es beim nächsten Upload von selbst wieder (nur wenn dort „Just-in-Time-Laden“ an ist). Sind `CHAT_MODEL` und `EXTRACTION_MODEL` verschieden eingestellt, zeigt die Auswahl bis zur ersten Wahl nur das Chat-Modell.
- **Auswertung nur für neue Uploads.** Dokumente, die nur in Paperless liegen (z. B. die Musterbescheide), haben keine
  Auswertung. Typ, Absender und Datum stammen dort aus Paperless, eine Person haben sie nicht.
- **Paperless nachträglich geändert:** Hat PaperMind eine eigene Angabe (Typ, Absender, Datum), zeigt die Dokumentliste
  diese. Eine Änderung direkt in Paperless sieht man dann in PaperMind nicht.
- **Fristen ohne Feiertage.** Wochenenden werden berücksichtigt, Feiertage nicht. Regeln mit anderem Bezug
  („3 Monate vor Vertragsende“, „zum Quartalsende“) rechnet der Code nicht aus, sie bleiben ohne Datum.
- **„Sicher“ kann täuschen:** Sehr kurze Werte oder Beträge, die zufällig als Zahl im Text stehen (z. B. eine Jahreszahl),
  gelten als belegt. Ein richtiger Wert im falschen Feld wird ebenfalls „sicher“.
- **Nachlesen und Auswerten:** Wird ein Upload neu gelesen, zeigt Prüfen die alte Auswertung, bis das Lesen fertig ist;
  während der neuen Auswertung verschwindet der Eintrag kurz und kommt danach wieder. Scheitert das Lesen, bleibt die alte
  Auswertung stehen; scheitert die neue Auswertung, fehlt der Eintrag, bis sie nachgeholt ist. Laufen Warteschlange und `POST /extract` gleichzeitig für denselben Upload,
  rechnet das Modell doppelt, das letzte Ergebnis gilt.
- **Viele Beträge oder Fristen:** Die Antwort des Modells ist auf 1.500 Tokens begrenzt. Wird sie abgeschnitten, meldet
  die Auswertung 502 und lässt sich nachholen.
- **Lange Dokumente werden gekürzt:** Über 36.000 Zeichen sieht die KI nur den Anfang (die Seite sagt das).
- **Duplikate erkennt PaperMind nur bei gleichem Inhalt** (Prüfsumme) und erst ab Dateien, die seit F01 ankamen. Derselbe
  Brief zweimal gescannt ergibt zwei Dokumente.
- **Stapel:** Seiten ohne Briefkopf (Kassenbon, Kalender) sind fast immer unsicher und gehen an den Menschen. Nach dem Teilen
  oder Verbinden eines abgelegten Dokuments liest die KI neu aus, von Hand geänderte Angaben bleiben am alten.
- **Blattzählung:** Sie stimmt nur, wenn das Papier in Scanreihenfolge in der Kiste liegt. Papier zu Dateien, die PaperMind als
  „schon vorhanden“ oder unlesbar aussortiert, gehört nicht hinein, sonst verschiebt sich alles danach.
- **Chat bei Tabellen schwach:** Steht die Antwort in einer Tabelle (z. B. Vertragskonditionen) und lenken andere Stellen
  ab, antwortet der Chat oft „nichts gefunden“ (Stichprobe in `docs/messungen.md`, Abschnitt 7).
- **Kopien im Eingang bleiben liegen:** `backend/data/eingang/` behält jede hochgeladene Datei (nicht eingecheckt,
  nicht im Zip). Private Dokumente dort bei Bedarf von Hand löschen.
- **Ältere Uploads** werden nicht von selbst gelesen. Nachlesen per `POST /api/uploads/{id}/read` (holt das Original
  aus Paperless, ändert dort nichts). Es gibt dafür noch keinen Knopf. Dokumente, die nur in Paperless liegen, bleiben
  unsichtbar. Eine vorhandene Textschicht im PDF wird nicht genutzt, jede Seite wird neu gelesen.
- **LM Studio muss laufen** (Port 1234) mit `lightonocr-3-0.8b` und `google/gemma-4-26b-a4b` (in LM Studio mit
  16.384 Tokens Kontext laden, etwa 16 GB). Ist es aus, warten neue Dokumente, und der Chat meldet einen Fehler.
- **Chat:** kein Verlauf (jede Frage für sich), keine Garantie gegen falsche Antworten. Fragen ohne Antwort
  erkennt die Suche nicht sicher, das entscheidet allein das Sprachmodell. Gemessen ist die Suche
  ([docs/messungen.md](docs/messungen.md)), die Antworten des Chats sind noch nicht systematisch geprüft.
- Die Stichwortsuche gibt es nur auf SQLite. BGE-M3 (ca. 2,3 GB) und der Reranker laden bei der ersten Suche.
  Einzelheiten in [docs/architektur.md](docs/architektur.md).
- **Anmeldung nur fürs Heimnetz gedacht:** ein Passwort, keine einzelnen Benutzer, kein HTTPS. Nicht ins Internet stellen.
- **Nur Python 3.12 getestet.** Der Code nutzt `X | None` und `StrEnum` und läuft deshalb
  nicht mit Python 3.9. Python 3.11 sollte gehen, ist aber nicht geprüft.
- **Datenbank-Migrationen nur vorwärts.** Beim Start passt das Backend den Aufbau selbst an und legt vorher eine Kopie
  `backend/data/papermind-sicherung-<Zeit>.db` an. Zurück geht es nur über diese Kopie. Sie werden nie gelöscht und
  enthalten Texte der Dokumente. Mit PostgreSQL sichert die App nicht.
- Die Typliste ist fest im Code (`backend/app/document_types.py`). Typen, die es nur in
  Paperless gibt (z. B. „Bescheid“), werden angezeigt, stehen aber nicht im Filter.
- Der Zeitraumfilter bezieht sich auf das Dokumentdatum aus Paperless, nicht auf den Upload.
- „Erneut versuchen“ auf der Seite „Hochladen“ schickt die Datei neu. Der gescheiterte Upload bleibt als eigener
  Eintrag mit Status `fehler` stehen.
- Paperless-AI oder andere Dienste können Titel und Typ nach dem Import ändern.
  PaperMind zeigt immer den Stand aus Paperless.
- Hochgeladene Dateien liest das Backend ganz in den Arbeitsspeicher (bis zur Höchstgröße).
- Der weiche Seitenwechsel nutzt View Transitions . Browser ohne diese Funktion
  wechseln die Seite ohne Animation, sonst funktioniert alles gleich.
- Der manuelle Durchgang im Browser (Klickwege, Smartphone-Breite, Tastatur) steht noch
  aus, siehe Checkliste in [docs/tests.md](docs/tests.md). Die Prüfen-Seite ist nur bei Desktop-Breite angesehen.

## Geplant für Meilenstein 3

- Feiertage bei Fristen.
- Chat zu einem einzelnen Dokument, Chat mit Werkzeugen.
- HyDE und Regeln je Dokumenttyp messen (siehe `docs/messungen.md`), ausführliche Tests (Ideen gesammelt).

## Docker Compose (Zusatz, ungetestet)

```bash
docker compose up --build
```

Das Backend sieht dort jede Anfrage aus dem Netz der Container kommen und antwortet deshalb erst mit gesetztem Passwort:
`docker compose exec backend python -m app.features.auth.command`.

Danach http://localhost:8080. Die Dateien sind geschrieben und syntaktisch geprüft,
die Container wurden aber noch nicht gebaut und gestartet.

## Abgabe als Zip

```bash
git archive --format=zip --prefix=PaperMind/ -o PaperMind-Meilenstein2.zip HEAD
```

Das Archiv enthält nur eingecheckte Dateien, also weder `node_modules`, `.venv`, `.env`
noch die Datenbankdatei. Für die Abgabe von Meilenstein 2 wurde die ZIP aus dem Arbeitsstand gebaut, ohne die
Notizen für KI-Sitzungen (`ki/`, `CLAUDE.md`, `.claude/`), weil sie auf private Ordner verweisen.

## Lizenz

Alle Rechte vorbehalten (Platzhalter, siehe [LICENSE](LICENSE)). Der Code ist eigenständig
entstanden, es wurde nichts aus Paperless-AI oder anderen Projekten übernommen.
Eingebundene Schriften: IBM Plex Sans und IBM Plex Mono (SIL Open Font License).
