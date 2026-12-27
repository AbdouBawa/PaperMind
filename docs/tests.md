# Testprotokoll Meilenstein 1

Stand: 16.11.2026. Paperless-ngx 3.4.2 (API-Version 10), Python 3.12.16, Node 26.

## 1. Automatische Tests

### Backend: 192 Tests, alle grün (Stand 2026-12-27)

Neu am 2026-12-27: `test_leitplanken.py` (die Prüfregeln sind nicht gelockert) und `test_claude_hooks.py` (Überspringen der
Git-Hooks ist gesperrt).


Neu am 2026-12-14: KI-Auswertung (`test_extraction.py`, 16 Tests: Umrechnen von Datum und Betrag im Code, Belegen im Text,
Fehler des Modells → 502/503/409, Fristen ab Dokumentdatum, Prüfliste, Auswertestand am Upload, „läuft“ vor „gelesen“,
unerwarteter Fehler und Neustart lassen nichts auf „läuft“ hängen), Fehlerfälle (`test_fehlerfaelle.py`, 12 Tests:
abgelehnter Import wird nicht gelesen bzw. wieder entfernt, Reranker und Suchmodell ohne Netz, `stop()` wartet begrenzt,
deutsche Meldungen bei 404/405/500, Fristen mit Bezug „vor Vertragsende“ ohne Datum, Ablehnung während der
Auswertung verwirft das Ergebnis, Prüfliste ohne abgelehnte Uploads) und `CHAT_TOP_K` (`test_chat.py`).

Seit Meilenstein 2 dazu: Suche (`test_search_*`, `test_chunking.py`), Chat (`test_chat.py`: Antwort mit Quellen, leerer Index
ohne Modellaufruf, 422, LM Studio aus → 503, Denkteil entfernt) und Lesen nach dem Upload (`test_reading_queue.py`: fertig,
Fehler, leeres Dokument, fehlende Datei, Neustart, Thread überlebt Fehler, Upload zeigt `read_status`). Alle mit unechten Modellen.
Die Liste unten beschreibt den Stand von Meilenstein 1, auch bei den Pfaden.

Aufruf: `cd backend && .venv/bin/pytest -v`. Paperless ist mit `respx` simuliert, die
Datenbank liegt im Arbeitsspeicher. Es geht keine Anfrage an eine echte Instanz.

Abgedeckt: Upload Erfolg, falsches Format, Inhalt passt nicht zur Endung, zu große Datei,
leere Datei, Paperless nicht erreichbar (503, Upload bleibt als `fehler`), Zeitüberschreitung,
Fehler von Paperless (502), abgelehnter Token, Statusabfrage (in Arbeit, fertig, Fehler,
Ausfall), Typen-Anlage idempotent, Dokumentliste mit Suche und Filtern, Detail,
Datei-Durchreichung, Ändern, Aufgaben-CRUD mit Filtern, Kennzahlen.

```
tests/test_document_types.py::test_start_legt_fehlende_typen_an PASSED
tests/test_document_types.py::test_typen_anlage_ist_idempotent PASSED
tests/test_document_types.py::test_vorhandene_typen_werden_unabhaengig_von_der_schreibweise_erkannt PASSED
tests/test_document_types.py::test_backend_startet_ohne_paperless_und_holt_abgleich_nach PASSED
tests/test_documents.py::test_liste_ist_schlank_und_loest_namen_auf PASSED
tests/test_documents.py::test_suche_filter_sortierung_und_seite_werden_uebersetzt PASSED
tests/test_documents.py::test_unbekannter_filtertyp_und_unbekannte_sortierung_ergeben_422 PASSED
tests/test_documents.py::test_umgekehrter_zeitraum_ergibt_422 PASSED
tests/test_documents.py::test_seite_hinter_dem_ende_ist_leer_statt_fehler PASSED
tests/test_documents.py::test_liste_meldet_ausfall_von_paperless_als_503 PASSED
tests/test_documents.py::test_fremder_typ_aus_paperless_wird_mit_namen_angezeigt PASSED
tests/test_documents.py::test_detail_liefert_metadaten PASSED
tests/test_documents.py::test_unbekanntes_dokument_ergibt_404 PASSED
tests/test_documents.py::test_vorschau_wird_durchgereicht PASSED
tests/test_documents.py::test_download_holt_das_original PASSED
tests/test_documents.py::test_thumbnail_wird_durchgereicht PASSED
tests/test_documents.py::test_datei_zu_unbekanntem_dokument_ergibt_404 PASSED
tests/test_documents.py::test_patch_schreibt_titel_und_typ_nach_paperless PASSED
tests/test_documents.py::test_patch_aendert_nur_gesendete_felder PASSED
tests/test_documents.py::test_patch_lehnt_leere_und_ungueltige_eingaben_ab PASSED
tests/test_documents.py::test_patch_auf_unbekanntes_dokument_ergibt_404 PASSED
tests/test_health.py::test_health_meldet_paperless_erreichbar PASSED
tests/test_health.py::test_health_bleibt_ok_wenn_paperless_nicht_erreichbar PASSED
tests/test_health.py::test_health_meldet_abgelehnten_token PASSED
tests/test_stats.py::test_leere_installation_hat_nullwerte PASSED
tests/test_stats.py::test_kennzahlen_aus_echten_daten PASSED
tests/test_stats.py::test_kennzahlen_ohne_paperless PASSED
tests/test_tasks.py::test_aufgabe_anlegen_mit_standardwerten PASSED
tests/test_tasks.py::test_aufgabe_anlegen_mit_allen_feldern PASSED
tests/test_tasks.py::test_ungueltige_aufgaben_werden_abgelehnt PASSED
tests/test_tasks.py::test_liste_ist_nach_faelligkeit_sortiert_ohne_frist_zuletzt PASSED
tests/test_tasks.py::test_filter_nach_status_frist_und_dokument PASSED
tests/test_tasks.py::test_aufgabe_aendern_und_abhaken PASSED
tests/test_tasks.py::test_teilweise_aenderung_laesst_andere_felder_stehen PASSED
tests/test_tasks.py::test_leere_aenderung_wird_abgelehnt PASSED
tests/test_tasks.py::test_aufgabe_loeschen PASSED
tests/test_tasks.py::test_unbekannte_aufgabe_ergibt_404 PASSED
tests/test_uploads.py::test_upload_wird_an_paperless_weitergegeben_und_gespeichert PASSED
tests/test_uploads.py::test_upload_ohne_typ_nutzt_sonstiges PASSED
tests/test_uploads.py::test_upload_mit_titel_und_praefix PASSED
tests/test_uploads.py::test_bild_wird_angenommen PASSED
tests/test_uploads.py::test_falsches_format_wird_abgelehnt PASSED
tests/test_uploads.py::test_umbenannte_datei_wird_am_inhalt_erkannt PASSED
tests/test_uploads.py::test_zu_grosse_datei_wird_abgelehnt PASSED
tests/test_uploads.py::test_leere_datei_wird_abgelehnt PASSED
tests/test_uploads.py::test_unbekannter_typ_wird_abgelehnt PASSED
tests/test_uploads.py::test_fehlende_datei_ergibt_422 PASSED
tests/test_uploads.py::test_paperless_nicht_erreichbar_ergibt_503_und_upload_bleibt_als_fehler PASSED
tests/test_uploads.py::test_zeitueberschreitung_ergibt_503 PASSED
tests/test_uploads.py::test_fehler_von_paperless_ergibt_502_und_upload_bleibt_als_fehler PASSED
tests/test_uploads.py::test_abgelehnter_token_ergibt_502_ohne_token_in_der_antwort PASSED
tests/test_uploads.py::test_status_bleibt_in_arbeit_solange_paperless_arbeitet PASSED
tests/test_uploads.py::test_status_wird_fertig_mit_dokument_id PASSED
tests/test_uploads.py::test_status_wird_fehler_mit_meldung_von_paperless PASSED
tests/test_uploads.py::test_statusabfrage_uebersteht_ausfall_von_paperless PASSED
tests/test_uploads.py::test_liste_zeigt_neueste_zuerst_und_gleicht_status_ab PASSED
tests/test_uploads.py::test_unbekannter_upload_ergibt_404 PASSED
tests/test_uploads.py::test_upload_grenzen_fuer_die_oberflaeche PASSED
============================== 58 passed in 1.34s ==============================
```

### Frontend: 64 Tests, alle grün (Stand 2026-12-27, die Liste unten ist von Meilenstein 1, auch bei den Pfaden)

Neu: Typfeld der Prüfansicht ist eine feste Auswahl (kein freier Text), Grenzen fürs Nachfragen (`features/uploads/polling.test.ts`).

Aufruf: `cd frontend && npm test`. Vitest mit Testing Library in jsdom.

Abgedeckt: Upload-Zeile (Typ ist Pflicht, Fortschritt, Status, Fehler mit „Erneut versuchen“),
Dateiprüfung (Format, Größe, doppelt), Typ-Auswahl (Suche, Tastatur), Aufgabenfarben nach
Fälligkeit, Review-Ampel und Review-Feld.

```
✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > zählt ganze Tage unabhängig von der Uhrzeit
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > stuft vergangene Fristen als überfällig ein
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > zählt heute und die sechs folgenden Tage zu dieser Woche
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > stuft alles ab dem siebten Tag als später ein
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > behandelt Aufgaben ohne Frist und erledigte Aufgaben neutral
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > ordnet überfällig rot, diese Woche gelb und später neutral zu
 ✓ src/lib/due.test.ts > Dringlichkeit nach Fälligkeit > beschreibt die Frist in Worten
 ✓ src/lib/fileValidation.test.ts > Prüfung ausgewählter Dateien > nimmt erlaubte Formate unabhängig von der Schreibweise der Endung an
 ✓ src/lib/fileValidation.test.ts > Prüfung ausgewählter Dateien > lehnt falsche Formate mit klarer Meldung ab
 ✓ src/lib/fileValidation.test.ts > Prüfung ausgewählter Dateien > lehnt zu große und leere Dateien ab
 ✓ src/lib/fileValidation.test.ts > Prüfung ausgewählter Dateien > erkennt doppelt ausgewählte Dateien, auch innerhalb derselben Auswahl
 ✓ src/lib/fileValidation.test.ts > Prüfung ausgewählter Dateien > hält gleichnamige Dateien mit anderem Inhalt auseinander
 ✓ src/components/tasks.test.tsx > Aufgabenfarben nach Fälligkeit > färbt überfällige Aufgaben rot
 ✓ src/components/tasks.test.tsx > Aufgabenfarben nach Fälligkeit > färbt diese Woche fällige Aufgaben gelb
 ✓ src/components/tasks.test.tsx > Aufgabenfarben nach Fälligkeit > zeigt spätere Aufgaben neutral mit Datum
 ✓ src/components/tasks.test.tsx > Aufgabenfarben nach Fälligkeit > färbt erledigte Aufgaben nicht mehr, auch wenn die Frist vorbei ist
 ✓ src/components/tasks.test.tsx > Aufgabenzeile > meldet Abhaken und Löschen
 ✓ src/components/tasks.test.tsx > Aufgabenzeile > verlinkt auf das zugehörige Dokument
 ✓ src/components/review.test.tsx > Ampel der Prüfansicht > ist grün bei hoher Sicherheit, gelb bei niedriger und rot ohne Wert
 ✓ src/components/review.test.tsx > Ampel der Prüfansicht > sortiert fehlende und unsichere Felder nach oben
 ✓ src/components/review.test.tsx > Ampel der Prüfansicht > zeigt den Punkt in der passenden Farbe und mit Textalternative
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > zeigt Wert, Sicherheit und Quelle
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > übernimmt per Enter auf der Zeile und springt weiter
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > verwirft per Knopf
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > zeigt den gewählten Typ und ist zunächst geschlossen
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > öffnet die Liste mit allen Typen und markiert den aktuellen
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > filtert über das Suchfeld, auch ohne Umlaute
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > zeigt Dateiname, Größe und den vorgewählten Typ „Sonstiges“
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > verlangt einen Typ: Ohne Auswahl erscheint ein Hinweis und das Feld ist als fehlerhaft markiert
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > meldet die Typ-Auswahl mit dem Schlüssel der Datei
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > entfernt die Datei über den Entfernen-Knopf
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > zeigt während der Übertragung den Fortschritt und sperrt Typ und Entfernen
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > zeigt nach der Übertragung den Importstatus
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > verlinkt nach dem Import auf das Dokument
 ✓ src/components/UploadRow.test.tsx > Upload-Zeile > zeigt im Fehlerfall die Meldung und bietet „Erneut versuchen“ an
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > speichert einen geänderten Wert
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > bietet bei fehlendem Wert „Eintragen“ statt „Übernehmen“ an
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > zeigt eine getroffene Entscheidung und lässt sie zurücknehmen
 ✓ src/components/review.test.tsx > Feld der Prüfansicht > nimmt die Aktionsknöpfe aus der Tab-Reihenfolge, damit Tab von Feld zu Feld springt
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > meldet, wenn die Suche nichts findet
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > übernimmt die Auswahl per Klick und schließt
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > lässt sich komplett mit der Tastatur bedienen
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > schließt mit Escape, ohne etwas zu ändern
 ✓ src/components/TypeSelect.test.tsx > Typ-Auswahl > zeigt einen Platzhalter, solange nichts gewählt ist
 Test Files  6 passed (6)
      Tests  44 passed (44)
```

Zusätzlich laufen `npm run typecheck` und `npm run build` ohne Fehler.

## 2. Lauf gegen die echte Paperless-Instanz (per API, mit curl)

Diese Schritte wurden am 16.11.2026 über den Vite-Proxy (`127.0.0.1:5173/api`) gegen das
laufende Backend und die echte Paperless-Instanz ausgeführt.

| Schritt | Ergebnis |
|---|---|
| Backend-Start legt die zwölf Typen in Paperless an | angelegt (IDs 2 bis 13), der vorhandene Typ „Bescheid“ blieb unberührt |
| Zweiter Start | nichts neu angelegt (idempotent) |
| `GET /api/health` | `reachable: true`, Version 3.4.2 |
| Upload `docs/testdaten/testvertrag.pdf` mit Typ „Vertrag“ | 201, Status `wird_verarbeitet` |
| Statusabfrage | nach 3 Sekunden `fertig`, `paperless_doc_id: 5` |
| `GET /api/documents?type=Vertrag` | 1 Treffer: „[PaperMind-Test] testvertrag“, Typ „Vertrag“ |
| `GET /api/documents/5` und `/file` | Metadaten korrekt, Vorschau 200 `application/pdf` |
| Suche `q=wohn` | 3 Treffer aus den Bestandsdokumenten |
| Seite hinter dem Ende (`page=5`) | leere Seite mit `count: 4`, kein Fehler |
| Thumbnail und Download von Dokument 4 | 200 `image/webp` bzw. PDF als Anhang |
| Upload einer `.txt`-Datei | 415 mit Meldung „nicht unterstütztes Format (.txt)“ |
| Upload einer absichtlich kaputten PDF | angenommen, danach Status `fehler` mit der Meldung von Paperless („InputFileError“) |
| `GET /api/documents/9999` | 404 „Dokument 9999 gibt es nicht.“ |

In Paperless entstand dabei genau ein neues Dokument (ID 5, Titel mit Präfix
`[PaperMind-Test]`). Die vier Bestandsdokumente wurden nicht verändert. Der kaputte
Testupload hat kein Dokument erzeugt.

## 3. Token-Prüfung

Gesucht wurde der echte Tokenwert (40 Zeichen) als Zeichenkette. Die Gegenprobe zeigt,
dass die Suche den Token findet, wo er stehen darf.

```
Gegenprobe (backend/.env, muss 1 sein):          1
Git-Verlauf, alle Commits mit Diffs:             0
Git-Objekte aller Commits (git grep):            0
Eingecheckte .env-Dateien:                       0
Frontend-Bundle frontend/dist (Dateien m. Treffer): 0
Frontend-Quelltext (Dateien mit Treffer):        0
Backend-Protokoll, 16 Zeilen (Treffer):             0
API-Antworten inkl. Kopfzeilen (Treffer):        0
```

Im Test `test_health_meldet_paperless_erreichbar` wird außerdem geprüft, dass der Token
nur als Kopfzeile an Paperless geht und nie in einer Adresse steht.

## 4. Nicht von mir getestet: Durchgang im Browser

Der manuelle Durchgang durch die Oberfläche steht noch aus und wird vom Projektinhaber
selbst gemacht. Geprüft ist bisher nur, dass alle sechs Seiten mit echten Daten laden und
die Browser-Konsole dabei keine Fehler zeigt. **Nicht** geprüft sind Klickwege, Aussehen
im Detail, Smartphone-Breite und Tastaturbedienung im echten Browser.

Checkliste für den Durchgang (Ergebnis bitte hier eintragen):

- [ ] **Hochladen:** `docs/testdaten/testrechnung.pdf` hineinziehen, Typ „Rechnung“ wählen
      (Suchfeld ausprobieren), „Alle hochladen“. Fortschritt, dann „wird verarbeitet“, dann
      „fertig“ mit Link „Dokument öffnen“.
- [ ] **Hochladen, Ablehnung:** eine `.txt`- oder `.docx`-Datei wählen → Meldung „Format
      nicht unterstützt“. Dieselbe PDF zweimal wählen → „schon ausgewählt“.
- [ ] **Hochladen, Fehler:** Paperless stoppen (`docker compose stop paperless` im Ordner
      `LokaleKI/paperless`), Datei hochladen → Fehlertext und „Erneut versuchen“. Paperless
      wieder starten, „Erneut versuchen“ → läuft durch.
- [ ] **Dokumente:** Liste zeigt Thumbnails, Titel, Typ, Absender, Person, Datum. Suche, Filter nach Person,
      Absender, Typ und Zeitraum (auch „ohne Angabe“), Sortierung, Gruppierung, Blättern. Klick öffnet die Detailansicht,
      „Zurück zur Liste“ zeigt dieselben Filter. Bei 375 px: Knopf „Filter“, Marken einzeln entfernen.
- [ ] **Detail:** PDF-Vorschau links, Metadaten rechts. Titel ändern (Stift), Typ ändern,
      „Original herunterladen“. Nur an Testdokumenten ändern, nicht an den vier Musterbescheiden.
- [ ] **Detail, Aufgaben:** Aufgabe zum Dokument anlegen, abhaken, löschen.
- [ ] **Übersicht:** Aufgaben mit Frist gestern, in drei Tagen und in einem Monat anlegen →
      rot, gelb, neutral. Kennzahlen zählen mit. „Neu angekommen“ zeigt den Status,
      „Wird gerade gelesen“ erscheint nur, solange etwas läuft.
- [ ] **Prüfen:** Tab springt zwischen den unsicheren Feldern, Enter übernimmt, E ändert,
      Entf verwirft. „Alle grünen übernehmen“. „In Kalender“ zeigt den Attrappen-Hinweis.
- [ ] **Chat:** Frage stellen → Antwort mit Quellen `[n]`. Danach oben etwas suchen und zurück: Das Gespräch steht noch da.
- [ ] **Suche (Kopfzeile):** Stichwort eingeben → Dokumente und passende Stellen mit Seite, „Im Chat fragen“ füllt das Feld.
- [ ] **Prüfen:** Neuer Upload erscheint nach „Ausgewertet“ von selbst; Typ ändern bietet nur die 12 Typen an.
- [ ] **Reiter „Prüfen“:** Die Zahl stimmt mit „Zu prüfen (n)“ überein und verschwindet, wenn alles entschieden ist.
- [ ] **Einstellungen (Zahnrad):** anderes Modell wählen, auswerfen, „Jetzt laden“ (LM Studio an).
- [ ] **Smartphone-Breite:** Fenster schmal ziehen (unter 768 px) → Leiste unten, Tabellen
      werden zu Listen.
- [ ] **Heimnetz (N04):** Passwort setzen, `npm run restart -- heimnetz`, am Handy anmelden, alle Seiten durchgehen, abmelden.
- [ ] **Tastatur:** Mit Tab durch eine Seite, Fokusrahmen überall sichtbar.

Hinweis: `testvertrag.pdf` liegt schon in Paperless (siehe Abschnitt 2). Für den eigenen
Durchgang deshalb `testrechnung.pdf` nehmen.

## 5. Ebenfalls nicht getestet

- Docker Compose: Die Dateien sind geschrieben und `docker compose config` meldet keine
  Fehler. Gebaut und gestartet wurden die Container nicht.
- Sehr große Dateien nahe 50 MB und TIFF-Dateien gegen die echte Instanz.
- Andere Browser als der eingebaute (Chromium).
- Python 3.9 oder 3.11. Entwickelt und getestet nur mit 3.12.
