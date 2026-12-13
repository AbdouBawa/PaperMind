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
| Nicht gefunden | 404 `not_found` |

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
| `lib/` | Reine Logik ohne React: Formate, Fälligkeit, Dateiprüfung, Review-Modell, Beispieldaten |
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
- Die Prüfansicht liest ihre Daten aus `lib/reviewSamples.ts` im Format `ReviewDocument`.
  In Meilenstein 2 kommt dieselbe Struktur aus einem Endpunkt.

### Lesen nach dem Upload und Chat (Meilenstein 2)

- `POST /uploads` gibt die Datei wie bisher an Paperless und legt sie danach in den Eingang
  (`INBOX_DIR/<upload_id>/<dateiname>`). `ReadingQueue` (`services/reading_queue.py`, ein Hintergrund-Thread) liest sie mit
  `LmStudioReader` (`services/reading.py`, Docling-VLM mit LightOnOCR-3 0.8B, Seiten auf 1600 px, 4 parallel) und ruft
  `SearchService.index_document` auf. Der Stand steht in der Tabelle `lesestand` (eigene Tabelle, damit `create_all` reicht).
  Beim Start werden Einträge mit `wartet`/`liest` neu eingereiht.
- `POST /chat` (`services/chat.py`): Suche (Top 5, mit Reranker) → nummerierte Abschnitte im Prompt → LM Studio
  (OpenAI-kompatibel, `CHAT_MODEL`, `reasoning_effort: none`) → Antwort mit `[n]`.
- Tests setzen unechte Modelle ein (`create_app(..., reader=, chat_model=)`), Lesen nach dem Upload und Reranker sind dort aus.
- Noch nicht: Textschicht-Vergleich, Prüfen mit echten Daten, KI-Extraktion der Felder, Rückschreiben nach Paperless.

### Suche (Meilenstein 2)

- `SearchService.index_document(upload_id, doc)` nimmt ein fertiges `DoclingDocument` **eines** Dokuments und ersetzt
  dessen Chunks in einer Transaktion (Chunks und Stichwortindex). Schlägt das Einbetten fehl, bleibt der alte Stand.
- `GET /api/search` ruft `SearchService.search` auf. Indexiert wird nach dem Upload (siehe oben).
- Ein Reranker (`app/services/reranking.py`, Einstellung `RERANKER_MODEL`, Standard `BAAI/bge-reranker-v2-m3`) ordnet
  die 20 besten Kandidaten neu. Gemessen hilft er deutlich (siehe `docs/messungen.md`) und kostet etwa 1,4 s je Anfrage.
- Einschränkungen: keine sichere Erkennung von Fragen ohne Antwort (auch der Reranker-Score trennt sie nur grob),
  Stichwortsuche nur auf SQLite, alle Vektoren werden je Anfrage geladen (numpy statt `sqlite-vec`, bei wenigen tausend
  Chunks ausreichend), Kontakt-Chunk und Fußzeilen-Erkennung sind eine Heuristik für Jobcenter-Briefe, Listenpunkte
  und Teile fett gedruckter Zeilen haben im `DoclingDocument` keinen eigenen Rahmen (Chunk-Rahmen kommen von den
  übrigen Blöcken, die Überschrift eines Chunks hat keinen Rahmen).
