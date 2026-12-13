# Backend-API

Alle Pfade beginnen mit `/api`. Antworten sind JSON. Im laufenden Backend gibt es eine
interaktive Übersicht unter `http://127.0.0.1:8001/api/docs`.

Fehler haben immer die Form `{"detail": "deutsche Meldung", "code": "…"}`.

## Zustand

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/health` | `{status, paperless: {reachable, version, detail}}`, immer 200 |
| GET | `/stats` | `documents_total` (oder `null`), `uploads_last_7_days`, `tasks_open`, `tasks_overdue`, `tasks_due_this_week`, `tasks_done` |
| GET | `/document-types` | `{default_type, types: [{name, paperless_id}]}` |

„Diese Woche“ heißt in `/stats` und in der Oberfläche: heute und die sechs folgenden Tage.

## Uploads

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/uploads/config` | `{max_upload_mb, allowed_extensions}` für die Prüfung im Browser |
| POST | `/uploads` | multipart: `file` (Pflicht), `document_type` (Standard „Sonstiges“), `title` (optional). Antwort 201 mit dem Upload |
| GET | `/uploads?limit=20` | Neueste zuerst, laufende Importe werden abgeglichen |
| GET | `/uploads/{id}` | Ein Upload, Status wird abgeglichen |

Upload: `{id, filename, chosen_type, status, error_text, paperless_task_id, paperless_doc_id, created_at}`.
Status: `hochgeladen`, `wird_verarbeitet`, `fertig`, `fehler`.
Mehrere Dateien: ein Aufruf je Datei.

## Dokumente

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/documents` | Parameter `q`, `type`, `date_from`, `date_to`, `sort`, `page`, `page_size` (höchstens 100) |
| GET | `/documents/{id}` | Metadaten |
| PATCH | `/documents/{id}` | `{title?, document_type?}`, schreibt nach Paperless zurück |
| GET | `/documents/{id}/file` | Vorschau. Mit `?download=true` das Original als Download |
| GET | `/documents/{id}/thumb` | Vorschaubild |

`sort`: `-created` (Standard), `created`, `-added`, `added`, `title`, `-title`.
`q` sucht in Titel und erkanntem Text (Paperless-Parameter `title_content`).
Liste: `{count, page, page_size, results}`. Dokument: `{id, title, document_type,
document_type_id, correspondent, created, added, mime_type, page_count, original_file_name}`.

## Aufgaben

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/tasks` | Filter `status` (`offen`/`erledigt`), `due_before` (Datum), `doc_id` |
| POST | `/tasks` | `{description, due_date?, priority?, paperless_doc_id?}` |
| PATCH | `/tasks/{id}` | `{description?, due_date?, priority?, status?}` |
| DELETE | `/tasks/{id}` | 204 |

Aufgabe: `{id, paperless_doc_id, description, due_date, priority, status, source, created_at}`.
`priority`: `niedrig`, `mittel`, `hoch`. `source`: `manuell` (in Meilenstein 1 immer), `ki`.

## Suche (Meilenstein 2)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/search?q=…&limit=5&upload_id=` | Sucht in den indexierten Dokumenten. `q` darf nicht leer sein (422), `limit` 1 bis 20. |

Antwort: `{query, hits: [{chunk_id, upload_id, text, headings, pages, boxes, is_contact, score, filename, paperless_doc_id}]}`.
`filename` und `paperless_doc_id` kommen aus dem Upload (`paperless_doc_id` ist `null`, solange Paperless noch importiert).
`boxes` ordnet jeder Seite Rahmen `[links, oben, rechts, unten]` als Anteil 0..1 zu (Ursprung oben links).
`upload_id` verweist auf den Eingang (`uploads.id`). Ohne indexierte Dokumente ist `hits` leer.
`score` ist ohne Reranker der RRF-Wert, mit Reranker (`RERANKER_MODEL`, Standard bge-reranker-v2-m3) dessen Wert.
Beide sind nur innerhalb einer Antwort vergleichbar.

## Chat (Meilenstein 2)

| Methode | Pfad | Beschreibung |
|---|---|---|
| POST | `/chat` | `{question}` (1 bis 500 Zeichen, sonst 422). Sucht die 5 besten Abschnitte und lässt das Sprachmodell daraus antworten. |

Antwort: `{question, answer, model, sources: [{n, cited, …Felder eines Suchtreffers}]}`. `n` ist die Nummer, die die Antwort
als `[n]` nennt, `cited` sagt, ob sie genannt wird. Ohne indexierte Dokumente: feste Antwort „Dazu habe ich in deinen
Dokumenten nichts gefunden.“ ohne Modellaufruf. LM Studio nicht erreichbar: 503, `code: chat_unavailable`.

## Lesestand am Upload

`POST /uploads/{id}/read` liest einen Upload (erneut) für Suche und Chat: ältere Uploads oder nach einem Lesefehler.
Fehlt die Datei im Eingang, holt das Backend das Original aus Paperless (`download/?original=true`, nur lesen).
404 bei unbekanntem Upload, 422, wenn das Lesen aus ist oder die Datei nirgends liegt.

`GET /uploads`, `GET /uploads/{id}` und `POST /uploads` liefern zusätzlich `read_status` (`wartet`, `liest`, `fertig`,
`fehler` oder `null` für nie eingereihte Uploads), `read_error`, `read_pages`, `read_seconds`.

## Genutzte Paperless-Endpunkte

Geprüft am Schema der laufenden Instanz (Paperless-ngx 3.4.2, API-Version 10):
`POST /api/documents/post_document/`, `GET /api/tasks/?task_id=`, `GET /api/documents/`
(`title_content`, `document_type__id`, `created__date__gte/lte`, `ordering`, `fields`),
`GET/PATCH /api/documents/{id}/`, `…/preview/`, `…/thumb/`, `…/download/?original=true`,
`GET/POST /api/document_types/`, `GET /api/correspondents/`.
