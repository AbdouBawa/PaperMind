# Backend-API

Alle Pfade beginnen mit `/api`. Antworten sind JSON. Im laufenden Backend gibt es eine
interaktive Übersicht unter `http://127.0.0.1:8001/api/docs`.

Fehler haben immer die Form `{"detail": "deutsche Meldung", "code": "…"}`, auch bei unbekannter Adresse
(404 `not_found`), falscher Methode (405 `http_error`) und unerwarteten Fehlern (500 `internal_error`, Einzelheiten nur
im Protokoll des Servers). Lässt sich ein lokales Modell nicht laden (z. B. ohne Internet beim ersten Start):
503 `model_unavailable`.

## Anmeldung (N04)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/auth/status` | `{password_set, logged_in}` |
| POST | `/auth/login` | `{password}`, setzt den Cookie `papermind_sitzung`. 401 `wrong_password`, 429 `login_locked` (mit `retry_after_seconds`), 409 `no_password_set` |
| POST | `/auth/logout` | 204, die Sitzung gilt danach nicht mehr |

Ist ein Passwort gesetzt, antwortet alles unter `/api` ohne Anmeldung mit 401 `login_required`, auch `/health`, `/docs` und
unbekannte Adressen. Ausnahmen: `/auth/status`, `/auth/login` und `GET /calendar/feed/{schlüssel}.ics` (kommt mit W02).
Ohne Passwort bekommen Anfragen, die nicht von diesem Rechner kommen, 403 `local_only`.
Schreibende Anfragen mit fremdem `Origin` bekommen immer 403 `foreign_origin`.

## Zustand

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/health` | `{status, paperless: {reachable, version, detail}, ai: {reachable}}`, immer 200. `ai`: antwortet LM Studio? |
| GET | `/stats` | `documents_total` (oder `null`), `uploads_last_7_days`, `tasks_open`, `tasks_overdue`, `tasks_due_this_week`, `tasks_done` |
| GET | `/document-types` | `{default_type, types: [{name, paperless_id}]}` |

„Diese Woche“ heißt in `/stats` und in der Oberfläche: heute und die sechs folgenden Tage.

## Uploads

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/uploads/config` | `{max_upload_mb, allowed_extensions}` für die Prüfung im Browser |
| POST | `/uploads` | multipart: `file` (Pflicht), `document_type` (optional, ohne entscheidet die KI), `title` (optional). Antwort 201 mit dem Upload. Gibt es dieselbe Datei schon: 200 mit dem früheren Upload und `duplicate: true` |
| GET | `/uploads?limit=20` | Neueste zuerst, laufende Importe werden abgeglichen |
| GET | `/uploads/{id}` | Ein Upload, Status wird abgeglichen |
| POST | `/uploads/{id}/retry` | Wiederholt den gescheiterten Schritt: Übergabe, Lesen oder Auswerten. 422, wenn die Datei fehlt oder inzwischen schon vorhanden ist |

Upload: `{id, filename, chosen_type, ai_type, status, error_text, paperless_task_id, paperless_doc_id, created_at, duplicate}`.
`chosen_type` ist `null`, wenn der Mensch nichts gewählt hat. `hochgeladen` heißt: sicher im Eingang, wartet auf die Übergabe
an Paperless. Ist Paperless aus, gestört oder lehnt es den Token ab, steht der Grund in `error_text`, und die Übergabe wird von selbst nachgeholt.
Status: `hochgeladen`, `wird_verarbeitet`, `fertig`, `fehler`. Bei mehrseitigen Dateien davor `wird_getrennt` und, wenn der
Mensch entscheiden muss, `trennung_offen`. `getrennt`: Die Datei wurde in einzelne Uploads geteilt. `ersetzt`: Das Dokument
wurde nachträglich geteilt oder verbunden, es gelten die neuen.
Mehrere Dateien: ein Aufruf je Datei.

## Scan-Ordner (F01)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/scans` | `{enabled, problem, pending, notices}`. `pending`: Dateien, die noch kopiert oder geprüft werden |
| POST | `/scans/{id}/retry` | Legt eine Datei aus `fehler` zurück in den Scan-Ordner. 404, wenn sie dort nicht mehr liegt |

Meldung: `{id, filename, kind (vorhanden | fehler), text, paperless_doc_id, created_at}`. Fehler stehen da, solange die Datei
in `fehler` liegt, „vorhanden“ 24 Stunden. Angenommene Dateien erscheinen als normale Uploads.

## Stapel trennen (F04)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/stacks` | Stapel, die auf eine Entscheidung warten |
| GET | `/stacks/{upload_id}` | Seiten eines Uploads, auch eines schon abgelegten |
| GET | `/stacks/{upload_id}/pages/{seite}` | Bild einer Seite (JPEG) |
| POST | `/stacks/{upload_id}/split` | `{starts: [3, 5]}`: Seiten, auf denen ein neues Dokument beginnt. Leer: Es bleibt ein Dokument |
| POST | `/stacks/{upload_id}/merge` | `{with_upload_id}`: hängt ein zweites abgelegtes Dokument hinten an |

Stapel: `{upload_id, filename, status, pages, blank, starts, next_id, next_filename}`. `starts`: `{page, new, sure, reason}` je
Stelle, an der etwas beginnt oder beginnen könnte. `split` und `merge` antworten mit `{upload_ids}` der entstandenen Uploads.
Bei abgelegten Dokumenten entstehen neue in Paperless, das alte bekommt `[ersetzt]` vor den Titel und wird nicht gelöscht.
Die Musterbescheide lassen sich nicht teilen oder verbinden (403).

## Kisten und Ablageort (F02)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/boxes` | Kisten: `[{number, active, last_sheet, documents}]`, `documents`: so viele Dokumente liegen darin |
| POST | `/boxes` | Legt die nächste Kiste an. Sie ist dann aktiv und beginnt bei Blatt 1 |
| PATCH | `/boxes/{number}` | `{active}`: Neues Papier kommt in diese Kiste oder in keine. Höchstens eine ist aktiv |
| DELETE | `/boxes/{number}` | Löscht die Kiste. Liegen Dokumente darin: 409 `box_in_use`, außer mit `?with_places=true`, dann verlieren sie ihren Ablageort. War sie aktiv, wird die Kiste davor aktiv |
| GET | `/uploads/{id}/place` | `{text, box, first_sheet, last_sheet}`, alles `null`: kein Ablageort |
| PUT | `/uploads/{id}/place` | `{box, first_sheet, last_sheet?}` setzt den Ablageort von Hand, `{box: null}` entfernt ihn |

Aufgaben (`/tasks`) und Quellen im Chat tragen den Text als `place`, z. B. „Kiste 2, Blatt 47–49“.

## Dokumente

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/documents` | Parameter `q`, `type`, `person_id`, `without_person`, `sender`, `without_sender`, `date_from`, `date_to`, `sort`, `group`, `page`, `page_size` (höchstens 100). Alle Filter gelten zusammen |
| GET | `/documents/senders` | Absender, zu denen es Dokumente gibt: `[{name, documents}]` |
| GET | `/documents/{id}` | Metadaten |
| PATCH | `/documents/{id}` | `{title?, document_type?}`, schreibt nach Paperless zurück |
| GET | `/documents/{id}/file` | Vorschau. Mit `?download=true` das Original als Download |
| GET | `/documents/{id}/thumb` | Vorschaubild |

`sort`: `-created` (Standard), `created`, `-added`, `added`, `title`, `-title`.
`q` sucht in Titel und erkanntem Text (Paperless-Parameter `title_content`).
`group`: `type`, `person` oder `month`. Gleiche Dokumente stehen dann zusammen, `sort` gilt innerhalb der Gruppe, „ohne
Angabe“ steht am Ende. `groups` nennt die Gruppen der Seite in der Reihenfolge von `results`:
`{value, count, on_page, continued}` (`value` leer: ohne Angabe, `count` über alle Seiten, `continued`: begann davor).
Typ, Absender und Datum gelten wie in PaperMind, sonst wie in Paperless (`docs/entscheidungen.md`, Nr. 33). Danach wird
auch gefiltert.
Liste: `{count, documents, page, page_size, results, groups}`. Dokument: `{id, title, document_type,
document_type_id, correspondent, persons, upload_id, created, added, mime_type, page_count, original_file_name}`. `upload_id`
ist `null`, wenn PaperMind das Dokument nicht selbst angenommen hat. `persons` nennt alle Personen mit Namen (W05).
`count` zählt die Zeilen, danach wird geblättert, `documents` die verschiedenen Dokumente. Beides ist gleich, außer bei
`group=person`: Dort steht ein Brief an mehrere unter jeder Person. Zusammen mit `person_id` gibt es nur die Gruppe dieser Person.

## Aufgaben

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/tasks` | Filter `status` (`offen`/`erledigt`), `due_before` (Datum), `doc_id`, `upload_id` |
| POST | `/tasks` | `{description, due_date?, priority?, paperless_doc_id?}` |
| PATCH | `/tasks/{id}` | `{description?, due_date?, priority?, status?, confirmed?}`. `confirmed: true` heißt „Stimmt so“ |
| DELETE | `/tasks/{id}` | 204. Von der KI Angelegtes kommt auch bei neuer Auswertung nicht wieder |

Aufgabe: `{id, paperless_doc_id, description, due_date, priority, status, source, created_at,
upload_id, needs_review, explanation}`. `priority`: `niedrig`, `mittel`, `hoch`. `source`: `manuell`, `ki` (aus einer
erkannten Frist). `needs_review`: „bitte prüfen“, der Grund oder Rechenweg steht in `explanation`.

## Kalender (W02)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/calendar/events` | Termine nach Tag und Uhrzeit, Filter `from`, `to` (Datum). Aufgaben kommen aus `/tasks` |
| POST | `/calendar/events` | `{title, day, start?, end?, place?, note?, paperless_doc_id?}`, Uhrzeiten als `HH:MM` |
| PATCH | `/calendar/events/{id}` | dieselben Felder, dazu `confirmed: true` („Stimmt so“) |
| DELETE | `/calendar/events/{id}` | 204. Von der KI Erkanntes kommt nicht wieder |
| GET | `/calendar/export.ics` | Offene Aufgaben mit Datum und alle Termine als Datei |
| GET | `/calendar/feed` | `{path}`: Abo-Link ohne Rechnername |
| POST | `/calendar/feed/renew` | Neuer Abo-Link, der alte liefert danach 404 |
| GET | `/calendar/feed/{schlüssel}.ics` | Für Kalender-Programme, geschützt nur durch den Schlüssel |

Termin: `{id, title, day, start, end, place, note, source, paperless_doc_id, upload_id, needs_review, explanation,
created_at}`. Ohne `start` ist er ganztägig.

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

## Modellwahl

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/models` | `{current, available: [{name, loaded}]}`: aktuelles Modell und die Chat-Modelle in LM Studio (ohne Lese-, Embedding- und OCR-Modelle). 503 `model_list_unavailable`, wenn LM Studio nicht antwortet. |
| PUT | `/api/models` | Body `{model}`. Setzt das Modell für Chat und Auswertung. Ein nicht geladenes Modell lädt das Backend mit `CHAT_CONTEXT_LENGTH` (Standard 16.384) und wirft vorher das bisherige Chat-Modell aus (kann Minuten dauern). 422 für unbekannte Modelle, 409 `models_busy`, wenn gerade gelesen oder ausgewertet wird oder schon ein Laden/Auswerfen läuft. 503 auch, wenn Laden oder Auswerfen scheitert (scheitert das Laden, ist das alte Modell schon ausgeworfen). Vor jeder Frage und Auswertung prüft das Backend, ob das Modell mit diesem Kontext geladen ist, und lädt es sonst neu. Die Wahl bleibt über einen Neustart gespeichert. |
| POST | `/api/models/start` | Startet den Server von LM Studio auf dem Rechner des Backends, ohne ein Modell zu laden. Antwort wie GET, 503, wenn er danach nicht antwortet. |
| POST | `/api/models/eject` | Wirft Chat- und Lese-Modell aus dem Speicher. 409 `models_busy` wie oben. Danach lädt LM Studio ein Modell bei Bedarf womöglich selbst, mit eigenem Standard-Kontext. Dasselbe Auswerfen löst das Backend nach `MODEL_IDLE_MINUTES` (Standard 30, 0 = nie) Leerlauf selbst aus, und `npm stop` ruft diesen Endpunkt auf. |

## Chat (Meilenstein 2)

| Methode | Pfad | Beschreibung |
|---|---|---|
| POST | `/chat` | `{question}` (1 bis 500 Zeichen, sonst 422). Sucht die besten Abschnitte (`CHAT_TOP_K`, Standard 5) und lässt das Sprachmodell daraus antworten. |

Antwort: `{question, answer, model, sources: [{n, cited, …Felder eines Suchtreffers}]}`. `n` ist die Nummer, die die Antwort
als `[n]` nennt, `cited` sagt, ob sie genannt wird. Ohne indexierte Dokumente: feste Antwort „Dazu habe ich in deinen
Dokumenten nichts gefunden.“ ohne Modellaufruf. LM Studio nicht erreichbar: 503, `code: chat_unavailable`.

### Gespräch mit Werkzeugen (F10)

| Methode | Pfad | Beschreibung |
|---|---|---|
| POST | `/chat/stream` | `{question, history: [{role: user\|assistant, text}], upload_id}`. Antwort als NDJSON, ein Ereignis je Zeile. `upload_id` beschränkt alle Werkzeuge auf dieses Dokument (404, wenn es fehlt). Das Backend nutzt die letzten 6 Nachrichten und speichert nichts. |
| GET | `/chat/documents/{upload_id}` | `{upload_id, title, filename, paperless_doc_id, place}` für die Anzeige „Fragt nur dieses Dokument“. |

Ereignisse (`type`), das letzte ist immer `done` oder `error`:

| Ereignis | Felder |
|---|---|
| `step` | `label`: was gerade läuft. Text davor war keine Antwort und wird verworfen |
| `text` | `text`: nächstes Stück der Antwort |
| `sources` | `sources: [{n, document, text, headings, pages, chunk_id}]`, immer die ganze Liste. `document` wie oben, `place` ist bis F02 `null` |
| `tasks` | `title`, `tasks: [{id, description, due_date, needs_review, document}]`, `overdue` (überfällige außerhalb der Liste) |
| `proposal` | `task`: Vorschlag zum Abhaken. Geändert wird nichts, das macht erst `PATCH /tasks/{id}` nach „Bestätigen“ |
| `done` | `model`, `cited`: Nummern der Quellen, die die Antwort nennt |
| `error` | `detail`, `code`, z. B. `chat_unavailable`. Kommt mit Status 200, weil der Strom dann schon läuft |

## Lesestand am Upload

`POST /uploads/{id}/read` liest einen Upload (erneut) für Suche und Chat: ältere Uploads oder nach einem Lesefehler.
Fehlt die Datei im Eingang, holt das Backend das Original aus Paperless (`download/?original=true`, nur lesen).
404 bei unbekanntem Upload, 422, wenn das Lesen aus ist, die Datei nirgends liegt oder Paperless den Import abgelehnt hat.

`GET /uploads`, `GET /uploads/{id}` und `POST /uploads` liefern zusätzlich `read_status` (`wartet`, `liest`, `fertig`,
`fehler` oder `null` für nie eingereihte Uploads), `read_error`, `read_pages`, `read_seconds`.
`GET /uploads`, `GET /uploads/{id}` und `POST /uploads/{id}/read` liefern außerdem den Stand der KI-Auswertung:
`extract_status` (`wartet`, `laeuft`, `fertig`, `fehler` oder `null`, wenn nie gestartet), `extract_error`, `extract_seconds`.
`laeuft` wird gesetzt, bevor das Lesen als fertig gilt, damit die Oberfläche lückenlos nachfragt. Läuft beim Neustart des
Backends noch eine Auswertung, wird sie wiederholt. Ist LM Studio aus, stehen Lesen und Auswerten auf `wartet` mit Grund in
`read_error` oder `extract_error` und laufen von selbst weiter, sobald es wieder da ist.

Lehnt Paperless den Import ab (z. B. Duplikat), wird nicht gelesen. War das Lesen schneller, werden Abschnitte und
Auswertung beim Abgleich wieder entfernt, damit das Dokument nicht in Suche, Chat und Prüfen auftaucht.

## KI-Auswertung und Prüfen (Meilenstein 2)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/uploads/{id}/extraction` | Gespeicherte Auswertung. 404, wenn es den Upload oder noch keine Auswertung gibt. |
| POST | `/uploads/{id}/extract` | Auswertung (neu) ausführen, synchron, gemessen 9 bis 75 s. 422, wenn Paperless den Import abgelehnt hat (auch während der Auswertung; das Ergebnis wird dann verworfen); 409 `not_read`, wenn der Upload nie gelesen wurde; 503 `extraction_unavailable`, wenn LM Studio fehlt; 502 `extraction_invalid` bei ungültiger Modellantwort (kein stilles Reparieren). |
| GET | `/review?limit=50` | Dokumente, bei denen Typ, Absender, Datum oder Person fehlt oder unsicher ist, oder mit einer unsicheren offenen Frist, neueste zuerst (`limit` 1 bis 100). Fristen dazu: `/tasks?upload_id=`. |

Auswertung: `{upload_id, status, chosen_type, ai_type, type_matches, fields, deadlines, amounts, truncated, model, seconds, error}`.
Feld: `{key, label, wert, konfidenz, quelle, roh}`. `konfidenz` ist eine **feste Regel, keine Wahrscheinlichkeit**:
0,95 = Wert steht wörtlich im gelesenen Text, 0,7 = von der KI formuliert (Titel, Zusammenfassung), 0,5 = nicht im Text
belegt, 0 = leer. Beim Typ: 0,95, wenn er zur Wahl beim Upload passt, sonst 0,5. Die Oberfläche zeigt den Wert als „x % sicher“.
Frist: `{beschreibung, art (festes_datum | relativ | ohne_datum), faellig_am, regel, quelle, konfidenz, berechnung}`.
Relative Fristen rechnet der Code ab dem Dokumentdatum (`berechnung` erklärt den Weg), nie „sicher“.
Prüf-Eintrag (`/review`): `{upload_id, filename, paperless_doc_id, title, fields, person, truncated, model}`,
`fields` wie unter „Angaben“.

## Angaben, Verlauf und Paperless (F06)

| Methode | Pfad | Beschreibung |
|---|---|---|
| GET | `/uploads/{id}/record` | Geltende Angaben, Person, Verlauf und Stand gegenüber Paperless. 404 vor der ersten Auswertung |
| PUT | `/uploads/{id}/fields/{key}` | Übernehmen oder ändern (`value`), verwerfen (`value: null`). 422 bei ungültigem Datum, Betrag oder Typ |
| POST | `/uploads/{id}/accept` | „Alles stimmt“: `{values: {feld: vorschlag}}` übernimmt die gezeigten Vorschläge. Was sich seitdem geändert hat oder kein gültiger Wert ist, bleibt offen |
| POST | `/uploads/{id}/confirm` | Alles nicht mehr Offene bestätigen und in Paperless eintragen |
| POST | `/changes/{id}/undo` | Letzte Änderung einer Angabe zurücknehmen. 409 `change_outdated`, wenn es eine neuere gibt |

Angabe: `{key, label, kind (text | date | amount | worded | type), value, proposal, confidence, reference, source (ki |
mensch), open, mirrored}`. `value` gilt, `proposal` schlägt die KI vor, `mirrored`: soll in Paperless stehen.
`sync`: `{automatic, protected, waiting, error}`. Eingetragen wird im Hintergrund, alle vier Endpunkte antworten sofort.
In Paperless landen Typ, Absender, Datum und Titel in den eingebauten Feldern, Person, Betrag und Zusammenfassung in eigenen
Feldern mit diesen Namen (PaperMind legt sie an). Dokumente 1 bis 4 sind gesperrt (403 `protected_document`).

## Personen (F14, W05)

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/persons` | Alle Personen mit Zahl der Dokumente |
| POST | `/api/persons` | Anlegen (`name`). 409 `person_conflict`, wenn es den Namen schon gibt, 422 bei mehreren Namen oder „Familie …“ |
| PATCH | `/api/persons/{id}` | Umbenennen (`name`), die alte Schreibweise bleibt gemerkt |
| POST | `/api/persons/{id}/merge` | Mit `into` zusammenführen: Dokumente und Schreibweisen gehen mit |
| DELETE | `/api/persons/{id}` | Löschen. Mit Dokumenten nur mit `replacement_id` oder `without_person=true`, sonst 409 `person_has_documents`. Andere Personen an gemeinsamen Dokumenten bleiben |
| GET | `/api/uploads/{id}/person` | Zuordnung, siehe unten |
| PUT | `/api/uploads/{id}/person` | Entscheidung des Menschen: `person_ids` nennt immer **alle** Personen, `new_name` kommt neu dazu, beides leer heißt „ohne Person“ |

Zuordnung: `{upload_id, status (zugeordnet | unklar | ohne_angabe), persons, read_name, candidates, preselected, several,
remembered, needs_review}`. `candidates` nennt bei „unklar“ mögliche Personen, `preselected` (IDs) die davon
angekreuzten. `several`: Der Brief geht an mehrere. `remembered`: Die Antwort gilt auch für spätere Briefe mit diesem Empfänger.
`GET /api/review` liefert die Zuordnung als `person`, `GET /api/documents` und `/api/documents/{id}` liefern `persons` (Namen)
und `upload_id`. `person_id` im `PUT` gibt es nicht mehr (422).

## Genutzte Paperless-Endpunkte

Geprüft am Schema der laufenden Instanz (Paperless-ngx 3.4.2, API-Version 10):
`POST /api/documents/post_document/`, `GET /api/tasks/?task_id=`, `GET /api/documents/`
(`title_content`, `ordering=id`, `fields`, `page`, `page_size`),
`GET/PATCH /api/documents/{id}/`, `…/preview/`, `…/thumb/`, `…/download/?original=true`,
`GET/POST /api/document_types/`, `GET /api/correspondents/`.
