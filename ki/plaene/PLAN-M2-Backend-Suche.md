# Plan: Chunking, Embedding und Suche im Backend (M2, Schritt 3), Stand 2026-12-13

Vorlage: `backend/tools/suche/prototyp.py` (gemessen, von Opus geprüft). Hintergrund: `ki/plaene/PLAN-M2-Chunking-Suche.md`.
Branch `m2-chunking-suche`. Kein Reranker, keine Oberfläche, kein Gemma. Das Lesen (OCR) hängt noch nicht im Backend:
Das Backend bekommt ein fertiges `DoclingDocument` und indexiert es.

## Bausteine (neue Dateien, nach dem bestehenden Muster api / services / db / schemas)
1. `app/services/chunking.py` (reine Logik, kein I/O)
   - `prepare_document(doc)`: nicht erkannte Fußzeilen (Regex) zu `page_footer` im Furniture-Layer.
   - `chunk_document(doc, tokenizer, max_tokens=512) -> list[ChunkData]`: HybridChunker, Bilder nicht serialisiert,
     Tabellen als Markdown, `contextualize` fürs Embedding, Rahmen je Seite auf 0..1 normiert (Ursprung oben links,
     Seitengröße aus `doc.pages`), Seiten als Liste, je Seite ein Kontakt-Chunk aus den Fußzeilen.
   - `ChunkData`: text, embed_text, headings, pages, boxes, is_contact. Der Tokenizer wird übergeben (Tests nutzen
     einen einfachen Wortzähler, produktiv der von BGE-M3).
2. `app/services/embedding.py`
   - Protokoll `Embedder` (`embed(texts) -> ndarray`, `tokenizer`, `model_name`).
   - `BgeM3Embedder`: lädt `sentence-transformers` erst bei der ersten Nutzung (App-Start bleibt schnell), MPS fp16,
     sonst CPU, normierte Vektoren.
3. `app/db/models.py` + `session.py`: neue Tabelle `chunks` (Spalten deutsch wie im Konzept): Dokument-ID, laufende Nummer,
   Text, Einbettungstext, Überschriften/Seiten/Rahmen als JSON-Text, Kontakt-Kennzeichen, Vektor als float32-BLOB,
   Modellname. Dazu eine FTS5-Tabelle `chunk_fts` (`unicode61 remove_diacritics 2`, rowid = Chunk-ID), in `init_db`
   nur auf SQLite angelegt. Nur neue Tabellen, `papermind.db` muss nicht gelöscht werden.
4. `app/db/repositories.py`: `ChunkRepository` (ersetzen je Dokument, löschen, alle Vektoren holen, FTS-Treffer).
5. `app/services/search.py`: `SearchService`
   - `index_document(document_id, doc)`: bestehende Chunks des Dokuments ersetzen (je Dokument chunken, nie über
     Dokumentgrenzen), dann einbetten und speichern. Atomar: schlägt das Einbetten fehl, bleibt der alte Stand.
   - `search(query, limit, document_id=None)`: Vektorsuche (Matrixprodukt mit numpy, bei dieser Größe ausreichend, kein
     sqlite-vec) plus FTS5 (Begriffe ohne Stoppwörter in Anführungszeichen mit OR, nie die rohe Frage), Mischung per RRF (k=60).
     Leere Frage oder ohne Begriffe: nur Vektorsuche. Treffer enthalten Dokument-ID, Seiten, Rahmen, Text, Überschriften.
6. `app/schemas/search.py` und `app/api/search.py`: `GET /api/search?q=…&limit=5&document_id=…`. Leere Frage ergibt 422.
   Der Embedder hängt an `app.state` und wird in Tests durch einen unechten ersetzt.
7. `backend/tools/suche/indexieren.py`: kleines Programm, das eine gespeicherte `dokument.json` je Dokument (Seitenbereich)
   in eine wählbare Datenbank indexiert und eine Frage stellt. Zum echten Durchspielen mit den 10 Seiten.
8. `requirements.txt`: `docling==2.157.0`, `docling-core==2.110.0` festschreiben, `sentence-transformers`/`transformers` beibehalten.

## Tests (pytest, bestehende bleiben grün)
- `test_chunking.py`: künstliches `DoclingDocument` (Überschriften, Absätze, Tabelle, Bild, Fußzeile): kein Bildtext im Chunk,
  Tabelle als Markdown, Fußzeile wird Kontakt-Chunk, Rahmen in 0..1, Seitenliste, zu lange Blöcke werden geteilt.
- `test_search.py` mit unechtem Embedder (Wortsack-Vektoren): Index und Suche, Ersetzen statt Verdoppeln, Filter auf ein
  Dokument, leere Frage (422), Frage ohne Treffer, Sonderzeichen in der Frage (FTS-Anfrage bricht nicht), API-Form.
- Echter Durchlauf (nicht in pytest): `indexieren.py` mit den 10 Seiten, danach einige der 29 Fragen, Zeit je Schritt melden.

## Doku und Abgrenzung
`docs/architektur.md`, `docs/api.md` um Suche ergänzen, Einschränkungen nennen: nur SQLite (FTS5), kein Reranker, keine
Erkennung von Fragen ohne Antwort, das Lesen hängt noch nicht am Upload, Vektoren im Arbeitsspeicher geladen. Kein Commit
ohne Anweisung. Keine Änderung an Paperless.

## Änderungen nach Prüfung durch den Advisor (Fable 5.2)
- **Dokument-ID = Upload-ID** (Eingang liegt vor Paperless, Konzept in `ki/prompts/PROMPT-M2-Pipeline.md`). Paperless-ID kommt
  über `uploads.paperless_doc_id`. Route `/api/search` (bestehende Routen sind englisch), in der Doku neben `/api/suche` genannt.
- **Abweichung vom Konzept:** Vektoren als BLOB mit numpy statt `sqlite-vec` (0.1.x, bei dieser Größe unnötig). Spalten bleiben
  so, dass ein Wechsel später ohne Umbau der API geht. In `docs/` als Einschränkung nennen.
- Das `DoclingDocument` als versionierte Datei speichern gehört zum Leseschritt (noch nicht im Backend), nicht in diesen Schritt.
- Docling geprüft: `BaseTokenizer` ist ableitbar (`count_tokens`, `get_max_tokens`, `get_tokenizer`), `doc.filter(page_nrs=…)` teilt.
- Ersetzen je Dokument in **einer Transaktion** (chunken und einbetten zuerst, dann Löschen und Schreiben von `chunks` und
  `chunk_fts`). Tests: Embedder wirft, dann bleibt der alte Stand. Nach dem Ersetzen findet die Stichwortsuche den alten Begriff nicht.
- Schwere Importe (`docling_core`, `transformers`, `torch`) erst in den Funktionen. Embedder über `create_app(...)` einsetzbar,
  Endpunkt als normales `def`, Modell-Laden mit Sperre. pytest-Laufzeit vorher und nachher vergleichen.
- **Kontakt-Chunk je Dokument** (nicht je Seite). Die Fußzeilen-Regex ist eine Heuristik für Jobcenter-Briefe, ebenso die
  Listenpunkte ohne Rahmen: unter Einschränkungen nennen.
- **Abnahme:** alle 29 Fragen über den Backend-`SearchService`, Hit@1 und Recall@3 neben die 20/26 und 22/26 des Prototyps,
  Chunking-Zeit je Seite getrennt. `indexieren.py` schreibt nie standardmäßig in `papermind.db`.
- **Reihenfolge:** 1 Chunking, 2 Repository und Suche mit Tests, 3 Endpunkt, 4 `indexieren.py` und Doku.

## Ergebnis zweite Messung (2026-12-13): zwei fremde Verträge, Fragen von einer KI geschrieben
Dokumente privat in `/Users/abdullah/LokaleKI/daten/eigene/dok4` (Fitnessvertrag, 11 Seiten, PDF mit Textschicht) und `dok5`
(Arbeitsvertrag, 7 Seiten, Handyfotos ohne Textschicht). Fragen: `/Users/abdullah/LokaleKI/ergebnisse/eigene/suche_fragen/`
(Sonnet 5.5, unabhängig, 12 je Dokument, 3 ohne Antwort). Lesen: `suche_tests/lauf_dok.py`, LightOnOCR-3 0.8B über Docling,
4 parallel: dok4 149 s (13,5 s je Seite), dok5 67 s (9,5 s je Seite). Alle gesuchten Antworten stehen im gelesenen Text.
- Gemeinsamer Index beider Verträge, Treffer zählt nur mit richtigem Dokument, Seite und Anker:
  Fitnessvertrag Hit@1 2/9, Recall@3 5/9, MRR 0,43. Arbeitsvertrag Hit@1 5/9, Recall@3 6/9, MRR 0,61, Dokument@1 0,78.
  Ohne Seitenbedingung Arbeitsvertrag 6/9 und 7/9, Fitnessvertrag unverändert. Deutlich schlechter als bei den Jobcenter-Briefen (22/26).
- **Schwäche 1 (Suche):** Alltagssprache wie „auf Eis legen“ oder „Studiokarte verloren“ findet die Stelle nicht, weil AGB,
  Widerruf und Datenschutz ähnliche Wörter enthalten. Der Vektor-Rang des richtigen Chunks war 7 bis 12. Hier hilft ein Reranker.
- **Schwäche 2 (Rahmen):** 11 von 116 Chunks haben keine Seite und keinen Rahmen, weil alle ihre Textstücke ohne Position sind
  (Listen, fette Teile). Das kostet Treffer bei der Seitenprüfung und das Markieren auf dem Foto. Die zurückgestellte Hülle um
  `_add_html_fragment` ist damit begründet.
- Fragen ohne Antwort: Top-Score 0,031 bis 0,033, gleich hoch wie bei Fragen mit Antwort, nicht trennbar.
- **Fehler im Messwerkzeug, behoben:** `doc.filter(page_nrs=…)` wirft Textstücke ohne Position weg. `indexieren.py` teilt
  jetzt nur noch Dokumente mit mehreren Briefen. Die Jobcenter-Messung (22/26) lief mit Filter und gehört neu gemessen.
  Im Backend wird nicht gefiltert.
