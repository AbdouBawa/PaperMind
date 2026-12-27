# Architektur

## Überblick

```
Browser (React)  ──/api──▶  PaperMind-Backend (FastAPI)  ──REST + Token──▶  Paperless-ngx
                                     │
                                     ▼
                           SQLite (eigene Tabellen)
```

- Der Browser spricht **nur** mit dem eigenen Backend unter `/api`. Er kennt weder die
  Adresse von Paperless noch den Token. Auch Vorschau, Thumbnail und Download werden vom
  Backend durchgereicht.
- Das Backend ist die einzige Stelle mit dem Paperless-Token (`backend/.env`). Die
  spätere KI-Logik gehört ebenfalls hierher.
- Paperless-ngx bleibt das Archiv (Dateien, OCR, Volltext). PaperMind speichert nur, was
  Paperless nicht kennt: die Uploads mit dem gewählten Typ, die Aufgaben und später den
  Änderungsverlauf.

## Backend (`backend/app`)

| Teil | Aufgabe |
|---|---|
| `main.py` | Baut die App (`create_app`), Start/Stopp: Datenbank, Paperless-Client, Typen-Abgleich |
| `config.py` | Einstellungen aus `backend/.env`, Token als `SecretStr` |
| `errors.py` | Eigene Fehlerklassen und einheitliches Fehlerformat `{detail, code}` |
| `places.py` | Ablageort: Kiste und Blatt je Seite, zählen, aufteilen, anzeigen (F02) |
| `inbox.py` | Eingang: Kopien aller angenommenen Dateien |
| `document_types.py` | Die zwölf festen Dokumenttypen |
| `web/` | Gemeinsames der Endpunkte: Zugriffsschutz (`access.py`), Abhängigkeiten (`deps.py`), Fehler als JSON (`error_handlers.py`), gebaute Oberfläche ausliefern (`ui.py`) |
| `paperless/client.py` | Einziger Zugriff auf Paperless (httpx, feste API-Version 10) |
| `paperless/stores.py` | Absender und eigene Felder: Name → Paperless-ID, Fehlendes wird angelegt |
| `paperless/type_registry.py` | Legt fehlende Typen in Paperless an, hält Name → Paperless-ID |
| `db/models.py` | Alle Tabellen (dazu `chunk_fts`, FTS5, nur SQLite) |
| `db/repositories/` | Datenzugriff, eine Datei je Tabelle. Die Endpunkte enthalten kein SQL |
| `db/session.py` | Engine und Sitzungen, SQLite-Sonderfälle an einer Stelle |
| `db/migrate.py`, `db/migrations/` | Migrationen beim Start, mit Sicherung davor |
| `features/<thema>/` | Je Thema ein Ordner: `routes.py` (Endpunkte), `schemas.py` (Formate der API), daneben die Logik |

| Thema (`features/`) | Inhalt neben Endpunkten und Formaten |
|---|---|
| `scan_folder` | `watcher.py` (Ordner abfragen, annehmen, verschieben, Meldungen) |
| `uploads` | `file_validation.py` (Endung, Dateisignatur, Größe), `intake.py` (Annahme, Duplikate, Wiederholen), `handover.py` (Übergabe an Paperless), `status.py` (Stand der Paperless-Aufgabe → eigener Status) |
| `reading` | `reader.py` (Lesen über LM Studio), `reading_queue.py` (Warteschlange) |
| `splitting` | `detect.py` (wo beginnt ein Dokument: KI und Aussehen), `pages.py` (PDF teilen und verbinden, leere Seiten, Seitenbilder), `service.py` (Ablauf, Entscheidung des Menschen, „ersetzt“) |
| `extraction` | `service.py` (Ablauf), `model.py`, `fields.py`, `text.py`, `values.py`, `result.py`, `deadlines.py` |
| `search` | `service.py` (Indexieren, Vektor + Stichwort per RRF), `chunking.py` (`DoclingDocument` → Chunks), `embedding.py` (BGE-M3, lädt erst bei der ersten Suche), `reranking.py` |
| `chat` | `service.py` (Antwort mit Quellen) |
| `persons` | `names.py` (Namen vergleichen, feste Regeln), `recipients.py` (Briefe an mehrere zerlegen), `first_names.py` (verbreitete Vornamen), `service.py` (zuordnen, zusammenführen, löschen) |
| `records` | `service.py` (geltende Angaben, entscheiden, zurücknehmen), `values.py`, `paperless_sync.py` (trägt im Hintergrund ein) |
| `llm` | `model_choice.py` (Modellwahl, Laden, Auswerfen), `model_idle.py` (Auswerfen im Leerlauf) |
| `documents` | `catalog.py` (geltende Angaben, filtern, sortieren, gruppieren), `lookups.py` (kurzer Zwischenspeicher für Absendernamen) |
| `auth` | `service.py` (Anmelden, Sitzungen, Sperre), `passwords.py` (scrypt), `command.py` (`npm run passwort`) |
| `boxes`, `document_types`, `tasks`, `stats`, `health` | nur Endpunkte und Formate |

Wer wen benutzen darf, prüft `import-linter` (Verträge in `backend/pyproject.toml`): `main` → `features` → `web` →
`paperless` und `db`. Zwischen den Themen: `scan_folder` → `uploads` → `reading` → `splitting` → `extraction` und `chat` → `search` → die übrigen.

### Zugriffsschutz (N04)

`web/access.py` sitzt als Middleware vor der ganzen App. Neue Endpunkte unter `/api` sind damit von selbst geschützt,
Ausnahmen stehen nur in der Liste `PUBLIC`. `tests/test_auth.py` ruft jede Route ohne Anmeldung auf und erwartet 401.

- **Ohne Passwort** zählt nur, ob die Anfrage von diesem Rechner kommt: Gegenstelle und `Host`-Kopf lokal, kein
  `X-Forwarded-For`. Der `Host`-Kopf fängt Seiten ab, deren Name auf 127.0.0.1 zeigt, und versehentlich offene Vermittler.
  Einen gefälschten `Host`-Kopf hinter einem offenen Vermittler erkennt das Backend nicht, darum weigert sich
  `vite.config.ts`, woanders als auf 127.0.0.1 zu lauschen.
- **Mit Passwort** zählt nur die Sitzung, auch auf diesem Rechner. In der Datenbank (`passwort`, `sitzungen`) stehen nur
  Hashes. Der Hash der Sitzung hängt am Passwort, ein neues Passwort macht also alle ungültig.
- **Fremde Seiten:** Cookie mit `HttpOnly` und `SameSite=Strict`, dazu muss `Origin` bei schreibenden Anfragen zu `Host`
  passen, samt Port.

### Ablauf eines Uploads

1. `POST /api/uploads` prüft Typ, Endung, Signatur und Größe. Bei Ablehnung entsteht kein Eintrag.
2. `Intake.accept` (`features/uploads/intake.py`) vergleicht die Prüfsumme (SHA-256) und legt Eintrag (Status
   `hochgeladen`), Kopie im Eingang und Lesestand gemeinsam an. Festgeschrieben wird zuletzt: Gibt es den Eintrag, liegt
   auch die Datei. Gescheiterte und in Paperless gelöschte Dokumente zählen nicht als Duplikat.
3. `PaperlessHandover` (`handover.py`) übergibt alles mit Status `hochgeladen` an `POST /api/documents/post_document/` und
   merkt sich die Aufgaben-ID. Status: `wird_verarbeitet`. Der Endpunkt versucht es sofort, ein Hintergrundlauf holt nach.
   Ist Paperless aus, gestört (5xx, höchstens eine Stunde) oder der Token falsch, bleibt der Upload auf `hochgeladen`. Lehnt
   es die Datei selbst ab, steht er auf `fehler`, die Antwort ist 502.
   Riss die letzte Übergabe ab, sucht der Lauf zuerst deren Importaufgabe, damit nichts doppelt entsteht.
4. `GET /api/uploads/{id}` fragt `GET /api/tasks/?task_id=…` ab. `success` → `fertig` mit
   Dokument-ID, `failure` → `fehler` mit der Meldung von Paperless.

### Stapel trennen (F04)

Eine Datei mit mehreren Seiten geht nicht sofort nach Paperless, sondern bekommt den Status `wird_getrennt`. Die
Warteschlange liest sie und fragt `StackService` (`features/splitting/service.py`):

1. `detect.py` lässt die KI je Seite entscheiden, ob ein neues Dokument beginnt, und prüft das unabhängig davon am Text
   (Seitenzahl, Briefkopf, Anrede). Sicher ist eine Stelle nur, wenn beide dasselbe sagen.
2. Ein Dokument: Der Upload geht unverändert weiter. Mehrere, alle sicher: Je Dokument entsteht ein eigener Upload mit
   eigener PDF, der große steht auf `getrennt`. Unsicher oder unlesbare Antwort: `trennung_offen`, der Stapel wartet
   unter „Prüfen“, nichts davon geht nach Paperless.
3. Der gelesene Stapel liegt in der Tabelle `stapel`. Die Teile übernehmen daraus ihre Seiten und werden nicht neu gelesen.

Leere Rückseiten bleiben beim Dokument davor. Teilen und Verbinden abgelegter Dokumente nutzt denselben Weg.

### Scan-Ordner (F01)

`ScanFolder` (`features/scan_folder/watcher.py`) fragt den Ordner aus `SCAN_FOLDER` alle 2 s ab, nur die oberste Ebene, ohne
versteckte und temporäre Dateien. Eine Datei ist fertig, wenn Größe und Änderungszeit 4 s gleich bleiben und sie sich öffnen
lässt (PDF: mit `%%EOF` am Ende). Was sich auch nach 30 s Ruhe nicht öffnen lässt, wandert nach `fehler`, mit Grund in
`scan_meldungen`. Danach `Intake.accept`, dann verschieben nach `erledigt`. Solange das aussteht, steht der Name in
`uploads.scan_datei`: Nach einem Abbruch wird nur das Verschieben nachgeholt. Überschrieben oder gelöscht wird nichts.

### Fehlerbehandlung

| Lage | Antwort |
|---|---|
| Paperless nicht erreichbar, Zeitüberschreitung | 503 `paperless_unreachable`, ein Upload wird trotzdem angenommen (201) und wartet |
| Paperless antwortet mit Fehler | 502 `paperless_error` |
| Paperless lehnt den Token ab | 502 `paperless_auth_failed` |
| Falsches Format / Inhalt passt nicht zur Endung | 415 `unsupported_file_type` |
| Datei zu groß | 413 `file_too_large` |
| Leere Datei | 400 `empty_file` |
| Ungültige Eingabe | 422 `validation_error` |
| Nicht gefunden, auch unbekannte Adresse | 404 `not_found` |
| Falsche Methode | 405 `http_error` |
| Lokales Modell lädt nicht (Suchmodell, Reranker) | 503 `model_unavailable`, der Reranker fällt still weg |
| LM Studio fehlt (Chat, Auswertung) | 503 `chat_unavailable` / `extraction_unavailable` |
| Ungültige KI-Antwort bei der Auswertung | 502 `extraction_invalid` |
| Nicht angemeldet | 401 `login_required` |
| Kein Passwort gesetzt und Anfrage aus dem Netz | 403 `local_only` |
| Schreibende Anfrage von einer fremden Seite | 403 `foreign_origin` |
| Unerwarteter Fehler | 500 `internal_error` (Einzelheiten nur im Protokoll) |

`/api/health`, `/api/stats`, `/api/document-types` und die Statusabfrage der Uploads
antworten auch dann mit 200, wenn Paperless fehlt. Sie liefern dann, was ohne Paperless
bekannt ist.

### Datenbank

SQLite-Datei `backend/data/papermind.db`. Spalten heißen wie im Konzept (deutsch), die
Python-Attribute englisch. Für PostgreSQL genügt eine andere `DATABASE_URL` (plus Treiber).

**Migrationen (Alembic):** Beim Start bringt `db/migrate.py` den Aufbau auf den aktuellen Stand. Steht etwas an und
sind schon Daten da, kopiert es die Datei vorher nach `papermind-sicherung-<Zeit>.db` daneben. Der erste Schritt
(`v0001_meilenstein2.py`) lässt vorhandene Tabellen stehen, so kommt auch eine Datenbank von vor den Migrationen mit.
Neuer Schritt: Datei `v000N_<thema>.py` in `db/migrations/versions/` mit `revision` und `down_revision` anlegen, von
Hand geschrieben. `tests/test_migrationen.py` meldet, wenn Modelle und Migrationen nicht zusammenpassen.
Einen Weg zurück gibt es nicht, dafür ist die Sicherung da. Sicherungen löscht die App nie.

## Frontend (`frontend/src`)

| Ordner | Inhalt |
|---|---|
| `app/` | `App.tsx` (Adressen), `Layout.tsx` (Reiter), `Header.tsx` (Suche, Zustand, Hochladen, Einstellungen), `SearchPage.tsx`, `SettingsPage.tsx`, `NotFoundPage.tsx`, `health.ts` |
| `features/<thema>/` | Je Thema ein Ordner: Seite, `api.ts` (Aufrufe), `types.ts`, `queries.ts` (TanStack Query), `components/`, eigene Logik |
| `components/ui/` | Bausteine aus shadcn (klein geschrieben: `button.tsx`, `select.tsx` …) und daraus Zusammengesetztes (`DatePicker.tsx`, `TypeSelect.tsx`, `Dropdown.tsx`, `states.tsx`, `basics.tsx`) |
| `hooks/` | `useDebouncedValue.ts` |
| `lib/` | `apiClient.ts` (einzige Stelle mit `fetch`), Formate, `cn.ts`, gemeinsamer Schlüssel der Kennzahlen |

Themen: `auth`, `dashboard`, `scans`, `uploads`, `splitting`, `documents`, `review`, `tasks`, `chat`, `persons`, `records`, `calendar`, `boxes`. Importiert wird über `@/` (= `src/`), im selben
Ordner über `./`. Erlaubt ist `app` → `features` → `components`, `hooks` → `lib`. Zwischen den Themen:
`dashboard` → `uploads`, `tasks`, `scans`; `review` → `uploads`, `documents`, `tasks`, `records`, `persons`, `splitting`;
`uploads` → `documents`; `documents` → `tasks`, `records`, `persons`, `boxes`, `splitting`; `records` → `persons`;
`calendar` → `tasks`.
oxlint sperrt alles andere (`frontend/.oxlintrc.json`).

Entscheidungen aus „Prüfen“ speichert das Backend sofort. Der Reiter zählt die Einträge aus `GET /api/review`.

`features/auth/components/AuthGate.tsx` umschließt alle Seiten und zeigt bei Bedarf die Anmeldung, ohne die Adresse zu
ändern. Antwortet das Backend mit `login_required`, meldet `apiClient.ts` das dorthin.

Der Vite-Dev-Server leitet `/api` an `127.0.0.1:8001` weiter. Dadurch braucht das Backend
keine CORS-Freigaben.

## Andockpunkte für Meilenstein 2 (KI)

- Neuer Dienst unter `features/` im Backend, aufgerufen nach erfolgreichem Import
  (Stelle: `features/uploads/status.py`, `_apply`, Zustand `success`).
- `uploads.gewaehlter_typ` ist die Musterlösung zum Messen der KI-Einordnung.
- `tasks.quelle` kennt schon den Wert `ki`.
- `aenderungsverlauf` hält je Änderung den Stand davor fest, `paperless_original` den ersten Stand aus Paperless. Beides
  braucht „Zurücknehmen“ (F06).
- Die Prüfansicht liest ihre Daten seit Meilenstein 2 aus `GET /api/review` (früher Beispieldaten).

### Lesen nach dem Upload und Chat (Meilenstein 2)

- `POST /uploads` und der Scan-Ordner legen die Datei zuerst in den Eingang (`INBOX_DIR/<upload_id>/<dateiname>`). `ReadingQueue` (`features/reading/reading_queue.py`, ein Hintergrund-Thread) liest sie mit
  `LmStudioReader` (`features/reading/reader.py`, Docling-VLM mit LightOnOCR-3 0.8B, Seiten auf 1600 px, 4 parallel) und ruft
  `SearchService.index_document` auf. Der Stand steht in der Tabelle `lesestand`.
  Beim Start werden Einträge mit `wartet`/`liest` neu eingereiht, ebenso unterbrochene Auswertungen. Ist LM Studio aus,
  bleiben Lesen und Auswerten auf `wartet` und kommen alle 30 s erneut dran.
- `POST /chat` (`features/chat/service.py`): Suche (Top 5, mit Reranker) → nummerierte Abschnitte im Prompt → LM Studio
  (OpenAI-kompatibel, `CHAT_MODEL`, `reasoning_effort: none`) → Antwort mit `[n]`.
- `POST /chat/stream` (`features/chat/conversation.py`, F10) nutzt die Oberfläche: Das Modell wählt Werkzeuge
  (`tools.py`: suchen, Aufgaben auflisten, nachschlagen, Abhaken vorschlagen), höchstens 4 Runden, die erste immer mit
  Werkzeug. Alle laufen über `read_only_session`, die jede Änderung abbricht. Einen Vorschlag zum Abhaken gibt es nur,
  wenn der Mensch es verlangt und in dieser Antwort noch kein Dokument gelesen wurde. „Diese Woche“ rechnet der Code
  (`WEEK_DAYS`, wie die Übersicht). Den Ablageort liefert später allein `DocumentFinder.place` (`documents.py`).
- Tests setzen unechte Modelle ein (`create_app(..., reader=, chat_model=, extraction_model=)`), Lesen nach dem Upload und
  Reranker sind dort aus.
- Beenden: `ReadingQueue.stop()` beendet den Thread nach dem laufenden Auftrag und wartet höchstens 10 s. Wartende Aufträge
  bleiben auf `wartet` und kommen beim nächsten Start neu dran.
- Lehnt Paperless den Import ab, liest die Warteschlange nicht (Prüfung vor dem Lesen und vor dem Indexieren). Wird die
  Ablehnung erst beim Abgleich bekannt (`refresh_uploads` in `features/uploads/status.py`), entfernt `UploadRepository.discard_derived`
  Abschnitte und Auswertung wieder; eine Auswertung, die währenddessen fertig wird, verwirft ihr Ergebnis, und `/review`
  überspringt abgelehnte Uploads. Laufende Importe verfolgt
  der Hintergrundlauf alle 10 s, auch wenn niemand die Seite offen hat.
- Noch nicht: Textschicht-Vergleich, Rückschreiben nach Paperless.

### KI-Auswertung: Typ, Felder, Fristen (Meilenstein 2)

- `ExtractionService.run(upload_id)` (`features/extraction/service.py`) läuft nach erfolgreichem Lesen in der Warteschlange
  (`EXTRACT_AFTER_READ`, Standard an) oder per `POST /uploads/{id}/extract`. Eingabe ist der **gelesene Text** aus der
  Tabelle `chunks` in Lesereihenfolge mit Seitenmarken, kein Dateiname, höchstens `EXTRACTION_MAX_CHARS` (36.000 Zeichen,
  sonst gekürzt und `truncated` vermerkt).
- Zwei Aufrufe an LM Studio (`EXTRACTION_MODEL`, Gemma 4 26B-A4B), beide mit `response_format: json_schema`:
  1. Typ aus der festen Liste der 12 Typen (Enum), Eingabe die ersten 4.000 Zeichen.
  2. Felder: Grundfelder (Titel, Absender, Empfänger, Datum, Betreff, Aktenzeichen, Gesamtbetrag, Zusammenfassung,
     Beträge, Fristen) plus eine Feldgruppe je Typfamilie (Rechnung, Bescheid, Vertrag).
- **Validierung im Code, nicht im Modell:** Datum und Betrag rechnet der Code um (`parse_date`, `parse_amount`). Jeder Wert
  wird im gelesenen Text gesucht: belegt → 0,95, nicht belegt → 0,5, von der KI formuliert → 0,7 (feste Regel, keine
  Wahrscheinlichkeit). Unbekannter Typ oder kaputtes JSON → Fehler 502, kein stilles Reparieren.
- **Fristen** (`features/extraction/deadlines.py`): Relative Fristen („innerhalb eines Monats nach Bekanntgabe“) rechnet der Code ab
  dem Dokumentdatum (Bekanntgabe +3 Tage, ab 2025 +4, Wochenende → Montag). **Feiertage fehlen.** Regeln mit anderem
  Bezug („vor Vertragsende“, „zum Quartalsende“) bleiben ohne Datum, statt falsch vorwärts gerechnet zu werden. Berechnete Fristen sind
  höchstens 0,7, `berechnung` erklärt den Weg.
- **Termine** (`features/calendar/appointments.py`): eigener Aufruf an das Modell, nur wenn eine Uhrzeit im Text steht. Gleiche
  Regeln beim Abgleich wie bei den Aufgaben. `ics.py` baut Download und Abo.
- **Aufgaben aus Fristen** (`features/tasks/deadlines.py`): legt nach jeder Auswertung Aufgaben an und gleicht sie ab. Was ein
  Mensch bearbeitet, abgehakt oder gelöscht hat, bleibt unverändert.
- Ergebnis in der eigenen Tabelle `extraktion`. `uploads.gewaehlter_typ` bleibt unverändert,
  **nach Paperless wird nichts geschrieben**. Scheitert die Auswertung, bleibt der Upload durchsuchbar; jede Ausnahme setzt
  den Stand auf `fehler`, nie bleibt er auf `laeuft` hängen (auch nicht nach einem Neustart).
- Oberfläche: Die Upload-Zeile zeigt „Wird ausgewertet“ und „Ausgewertet“, die Prüfen-Seite holt `GET /api/review` und lädt
  neu, sobald eine Auswertung fertig wird. Die Seiten fragen nur begrenzt nach (`lib/polling.ts`: höchstens 15 min ohne
  Änderung, 20 Fehlversuche in Folge, Uploads älter als 1 h lösen kein Nachfragen mehr aus).

### Suche (Meilenstein 2)

- `SearchService.index_document(upload_id, doc)` nimmt ein fertiges `DoclingDocument` **eines** Dokuments und ersetzt
  dessen Chunks in einer Transaktion (Chunks und Stichwortindex). Schlägt das Einbetten fehl, bleibt der alte Stand.
- `GET /api/search` ruft `SearchService.search` auf. Indexiert wird nach dem Upload (siehe oben).
- Ein Reranker (`features/search/reranking.py`, Einstellung `RERANKER_MODEL`, Standard `BAAI/bge-reranker-v2-m3`) ordnet
  die 20 besten Kandidaten neu. Gemessen hilft er deutlich (siehe `docs/messungen.md`) und kostet etwa 1,4 s je Anfrage.
  Lädt er nicht (z. B. ohne Internet beim ersten Start), sucht die App ohne ihn weiter und versucht es erst nach einem
  Neustart wieder. Lädt das Suchmodell BGE-M3 nicht, antwortet die Suche mit 503 `model_unavailable`.
- Einschränkungen: keine sichere Erkennung von Fragen ohne Antwort (auch der Reranker-Score trennt sie nur grob),
  Stichwortsuche nur auf SQLite, alle Vektoren werden je Anfrage geladen (numpy statt `sqlite-vec`, bei wenigen tausend
  Chunks ausreichend), Kontakt-Chunk und Fußzeilen-Erkennung sind eine Heuristik für Behördenbriefe, Listenpunkte
  und Teile fett gedruckter Zeilen haben im `DoclingDocument` keinen eigenen Rahmen (Chunk-Rahmen kommen von den
  übrigen Blöcken, die Überschrift eines Chunks hat keinen Rahmen).
