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
| `api/` | Je ein Router: `health`, `document_types`, `uploads`, `documents`, `tasks`, `stats` |
| `services/paperless.py` | Einziger Zugriff auf Paperless (httpx, feste API-Version 10) |
| `services/type_registry.py` | Legt fehlende Typen in Paperless an, hält Name → Paperless-ID |
| `services/file_validation.py` | Endung, Dateisignatur, Größe |
| `services/upload_status.py` | Übersetzt den Stand der Paperless-Aufgabe in den eigenen Status |
| `services/lookups.py` | Kurzer Zwischenspeicher für Absendernamen |
| `db/models.py` | Tabellen `uploads`, `tasks`, `aenderungsverlauf` |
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
