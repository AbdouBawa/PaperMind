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
| `document_types.py` | Die zwölf festen Dokumenttypen |
| `api/` | Je ein Router: `health`, `document_types`, `uploads`, `documents`, `tasks`, `stats`, `search` |
| `services/paperless.py` | Einziger Zugriff auf Paperless (httpx, feste API-Version 10) |
| `services/type_registry.py` | Legt fehlende Typen in Paperless an, hält Name → Paperless-ID |
| `services/file_validation.py` | Endung, Dateisignatur, Größe |
| `services/upload_status.py` | Übersetzt den Stand der Paperless-Aufgabe in den eigenen Status |
| `services/lookups.py` | Kurzer Zwischenspeicher für Absendernamen |
| `services/chunking.py` | `DoclingDocument` → Chunks (HybridChunker, Markdown-Tabellen, keine Bilder, Kontakt-Chunk, Rahmen 0..1) |
| `services/embedding.py` | BGE-M3 lokal (sentence-transformers, MPS), lädt erst bei der ersten Suche |
| `services/search.py` | Indexieren je Dokument, Suche: Vektor + Stichwort (FTS5), gemischt per RRF |
| `db/models.py` | Tabellen `uploads`, `tasks`, `aenderungsverlauf`, `chunks` (dazu `chunk_fts`, FTS5, nur SQLite) |
| `db/repositories.py` | Datenzugriff. Die Endpunkte enthalten kein SQL |
| `db/session.py` | Engine und Sitzungen, SQLite-Sonderfälle an einer Stelle |
| `schemas/` | Pydantic-Formate der API |

### Ablauf eines Uploads

1. `POST /api/uploads` prüft Typ, Endung, Signatur und Größe. Bei Ablehnung entsteht kein Eintrag.
2. Der Upload wird mit Status `hochgeladen` gespeichert.
3. Das Backend übergibt die Datei an `POST /api/documents/post_document/` und merkt sich die
   Aufgaben-ID. Status: `wird_verarbeitet`.
   Scheitert die Übergabe, bleibt der Upload mit Status `fehler` und Fehlertext gespeichert,
   die Antwort ist 502 oder 503.
4. `GET /api/uploads/{id}` fragt `GET /api/tasks/?task_id=…` ab. `success` → `fertig` mit
   Dokument-ID, `failure` → `fehler` mit der Meldung von Paperless.

### Fehlerbehandlung

| Lage | Antwort |
|---|---|
| Paperless nicht erreichbar, Zeitüberschreitung | 503 `paperless_unreachable` |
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
| Unerwarteter Fehler | 500 `internal_error` (Einzelheiten nur im Protokoll) |

`/api/health`, `/api/stats`, `/api/document-types` und die Statusabfrage der Uploads
antworten auch dann mit 200, wenn Paperless fehlt. Sie liefern dann, was ohne Paperless
bekannt ist.

### Datenbank

SQLite-Datei `backend/data/papermind.db`. Spalten heißen wie im Konzept (deutsch), die
Python-Attribute englisch. Tabellen werden beim Start mit `create_all` angelegt.
Für PostgreSQL genügt eine andere `DATABASE_URL` (plus Treiber). Migrationen (Alembic)
gibt es noch nicht, siehe „Bekannte Einschränkungen“ im README.

## Frontend (`frontend/src`)

| Ordner | Inhalt |
|---|---|
| `api/` | `client.ts` (fetch-Hülle, Fehler), `endpoints.ts` (alle Aufrufe), `types.ts` |
| `hooks/` | `queries.ts` (TanStack Query: Schlüssel, Abrufe, Änderungen), `useDebouncedValue.ts` |
| `lib/` | Reine Logik ohne React: Formate, Fälligkeit, Dateiprüfung, Review-Modell, Grenzen fürs Nachfragen |
| `components/` | Layout, Grundbausteine (`ui.tsx`), Zustände, Typ-Auswahl, Upload-Zeile, Aufgaben, Review |
| `pages/` | Eine Datei je Seite |

Der Vite-Dev-Server leitet `/api` an `127.0.0.1:8001` weiter. Dadurch braucht das Backend
keine CORS-Freigaben.

## Andockpunkte für Meilenstein 2 (KI)

- Neuer Dienst `services/ai_*.py` im Backend, aufgerufen nach erfolgreichem Import
  (Stelle: `upload_status._apply`, Zustand `success`).
- `uploads.gewaehlter_typ` ist die Musterlösung zum Messen der KI-Einordnung.
- `tasks.quelle` kennt schon den Wert `ki`.
- `aenderungsverlauf` ist angelegt und wartet auf „Rückgängig“.
- Die Prüfansicht liest ihre Daten seit Meilenstein 2 aus `GET /api/review` (früher Beispieldaten).

### Lesen nach dem Upload und Chat (Meilenstein 2)

- `POST /uploads` gibt die Datei wie bisher an Paperless und legt sie danach in den Eingang
  (`INBOX_DIR/<upload_id>/<dateiname>`). `ReadingQueue` (`services/reading_queue.py`, ein Hintergrund-Thread) liest sie mit
  `LmStudioReader` (`services/reading.py`, Docling-VLM mit LightOnOCR-3 0.8B, Seiten auf 1600 px, 4 parallel) und ruft
  `SearchService.index_document` auf. Der Stand steht in der Tabelle `lesestand` (eigene Tabelle, damit `create_all` reicht).
  Beim Start werden Einträge mit `wartet`/`liest` neu eingereiht.
- `POST /chat` (`services/chat.py`): Suche (Top 5, mit Reranker) → nummerierte Abschnitte im Prompt → LM Studio
  (OpenAI-kompatibel, `CHAT_MODEL`, `reasoning_effort: none`) → Antwort mit `[n]`.
- Tests setzen unechte Modelle ein (`create_app(..., reader=, chat_model=, extraction_model=)`), Lesen nach dem Upload und
  Reranker sind dort aus.
- Beenden: `ReadingQueue.stop()` beendet den Thread nach dem laufenden Auftrag und wartet höchstens 10 s. Wartende Aufträge
  bleiben auf `wartet` und kommen beim nächsten Start neu dran.
- Lehnt Paperless den Import ab, liest die Warteschlange nicht (Prüfung vor dem Lesen und vor dem Indexieren). Wird die
  Ablehnung erst beim Abgleich bekannt (`upload_status.refresh_uploads`), entfernt `UploadRepository.discard_derived`
  Abschnitte und Auswertung wieder; eine Auswertung, die währenddessen fertig wird, verwirft ihr Ergebnis, und `/review`
  überspringt abgelehnte Uploads. Eine kleine Lücke bleibt: Lehnt Paperless erst ab, nachdem schon indexiert ist, und
  fragt niemand den Stand ab, bleibt der Upload durchsuchbar, bis jemand die Upload-Liste öffnet.
- Noch nicht: Textschicht-Vergleich, Rückschreiben nach Paperless.

### KI-Auswertung: Typ, Felder, Fristen (Meilenstein 2)

- `ExtractionService.run(upload_id)` (`services/extraction.py`) läuft nach erfolgreichem Lesen in der Warteschlange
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
- **Fristen** (`services/deadlines.py`): Relative Fristen („innerhalb eines Monats nach Bekanntgabe“) rechnet der Code ab
  dem Dokumentdatum (Bekanntgabe +3 Tage, ab 2025 +4, Wochenende → Montag). **Feiertage fehlen.** Regeln mit anderem
  Bezug („vor Vertragsende“, „zum Quartalsende“) bleiben ohne Datum, statt falsch vorwärts gerechnet zu werden. Berechnete Fristen sind
  höchstens 0,7, `berechnung` erklärt den Weg.
- Ergebnis in der eigenen Tabelle `extraktion` (`create_all` reicht). `uploads.gewaehlter_typ` bleibt unverändert,
  **nach Paperless wird nichts geschrieben**. Scheitert die Auswertung, bleibt der Upload durchsuchbar; jede Ausnahme setzt
  den Stand auf `fehler`, nie bleibt er auf `laeuft` hängen (auch nicht nach einem Neustart).
- Oberfläche: Die Upload-Zeile zeigt „Wird ausgewertet“ und „Ausgewertet“, die Prüfen-Seite holt `GET /api/review` und lädt
  neu, sobald eine Auswertung fertig wird. Die Seiten fragen nur begrenzt nach (`lib/polling.ts`: höchstens 15 min ohne
  Änderung, 20 Fehlversuche in Folge, Uploads älter als 1 h lösen kein Nachfragen mehr aus).

### Suche (Meilenstein 2)

- `SearchService.index_document(upload_id, doc)` nimmt ein fertiges `DoclingDocument` **eines** Dokuments und ersetzt
  dessen Chunks in einer Transaktion (Chunks und Stichwortindex). Schlägt das Einbetten fehl, bleibt der alte Stand.
- `GET /api/search` ruft `SearchService.search` auf. Indexiert wird nach dem Upload (siehe oben).
- Ein Reranker (`app/services/reranking.py`, Einstellung `RERANKER_MODEL`, Standard `BAAI/bge-reranker-v2-m3`) ordnet
  die 20 besten Kandidaten neu. Gemessen hilft er deutlich (siehe `docs/messungen.md`) und kostet etwa 1,4 s je Anfrage.
  Lädt er nicht (z. B. ohne Internet beim ersten Start), sucht die App ohne ihn weiter und versucht es erst nach einem
  Neustart wieder. Lädt das Suchmodell BGE-M3 nicht, antwortet die Suche mit 503 `model_unavailable`.
- Einschränkungen: keine sichere Erkennung von Fragen ohne Antwort (auch der Reranker-Score trennt sie nur grob),
  Stichwortsuche nur auf SQLite, alle Vektoren werden je Anfrage geladen (numpy statt `sqlite-vec`, bei wenigen tausend
  Chunks ausreichend), Kontakt-Chunk und Fußzeilen-Erkennung sind eine Heuristik für Behördenbriefe, Listenpunkte
  und Teile fett gedruckter Zeilen haben im `DoclingDocument` keinen eigenen Rahmen (Chunk-Rahmen kommen von den
  übrigen Blöcken, die Überschrift eines Chunks hat keinen Rahmen).
