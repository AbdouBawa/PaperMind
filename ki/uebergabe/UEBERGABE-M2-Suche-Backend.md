# Übergabe: M2, Suche im Backend gebaut und gemessen (Stand 2026-12-13, Branch `m2-chunking-suche`)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf Deutsch, kurz, in einfachen Worten. Lies zuerst `AGENTS.md`, dann diese Datei.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-OCR-Docling.md` (OCR-Wahl, Docling, Nachtrag zu den fehlenden Rahmen).
Der Nutzer hat **wenig Token-Budget**: effizient arbeiten, Subagenten sparsam und günstig einsetzen, nur ein Ergebnis je Frage berichten.

## Kurz: wo wir stehen
Kette: Foto → LightOnOCR-3 0.8B über Docling (`DoclingDocument`) → `HybridChunker` → BGE-M3 (lokal) → SQLite → Suche.
- **Gebaut im Backend** (nicht committet): Chunking, Embedding, Suchdienst, Tabelle `chunks` + FTS5, `GET /api/search`, 96 Tests grün.
- **Nicht gebaut:** Das Lesen (OCR) hängt **nicht** am Upload. Es wird nichts automatisch indexiert, die App findet also noch nichts.
  Keine Oberfläche für die Suche. Kein Reranker. Kein Gemma (nur auf Wunsch des Nutzers, erst nach der OCR-Wahl).
- **Zuletzt gemessen** (zwei fremde Verträge): Suche deutlich schlechter als auf den Jobcenter-Briefen. Zwei echte Schwächen, siehe unten.
- Git: Branch `m2-chunking-suche`. Commit `0ffb1a6` (auf `m2-weg-b`: Messskripte, Übergaben) und `af8f740` (Such-Prototyp + Plan).
  **Alles Folgende ist nicht committet** (Backend-Suche, Tests, Doku, `indexieren.py`). Commit und Push nur auf Anweisung des Nutzers.
  Commit-Message deutsch („Backend: …“), am Ende die Zeile `Co-Authored-By: <aktuelles Modell> <noreply@anthropic.com>` laut System-Hinweis.

## Was gebaut wurde (alles unter `backend/`)
| Datei | Aufgabe |
|---|---|
| `app/services/chunking.py` | `prepare_document` (nicht erkannte Fußzeilen → `page_footer`, Regex für Jobcenter-Briefe), `chunk_document(doc, tokenizer)`: HybridChunker, Bilder nicht serialisiert (sonst „QR code“ in Chunks), Tabellen als Markdown, `contextualize` fürs Embedding, Rahmen je Seite auf 0..1 normiert (Ursprung oben links, Seitengröße aus `doc.pages`), ein Kontakt-Chunk je Dokument. Die Chunk-Höchstgröße kommt **nur vom Tokenizer** (ein `max_tokens`-Parameter an `HybridChunker` wirkt nicht, wurde entfernt). |
| `app/services/embedding.py` | Protokoll `Embedder`, `BgeM3Embedder` (sentence-transformers, MPS fp16, lädt erst bei der ersten Nutzung, ca. 8 bis 10 s). `CHUNK_MAX_TOKENS = 512`. |
| `app/services/search.py` | `SearchService.index_document(upload_id, doc)` (ersetzt je Dokument in **einer Transaktion**, Fehler beim Einbetten lässt den alten Stand), `search(frage, limit, upload_id)`: Vektor (numpy-Matrixprodukt) + FTS5 (`unicode61`, Begriffe ohne Stoppwörter als `"wort"*` mit OR, nie die rohe Frage), gemischt per RRF (k = 60). `build_match_query`, `reciprocal_rank_fusion`. |
| `app/db/models.py`, `session.py`, `repositories.py` | Tabelle `chunks` (deutsche Spaltennamen), FTS5-Tabelle `chunk_fts` (nur SQLite, in `init_db`), `ChunkRepository`. Nur neue Tabellen, `papermind.db` muss nicht gelöscht werden. |
| `app/api/search.py`, `schemas/search.py`, `api/deps.py`, `main.py` | `GET /api/search?q=&limit=1..20&upload_id=`: leere Frage → 422, Antwort `{query, hits:[{chunk_id, upload_id, text, headings, pages, boxes, is_contact, score}]}`. `create_app(settings, embedder=None)`; Embedder in `app.state.search_service`. |
| `tests/doc_helpers.py`, `test_chunking.py`, `test_search_service.py`, `test_search_api.py`, `conftest.py` | Künstliches `DoclingDocument`, Wortzähler-Tokenizer (`get_tokenizer` muss eine **Zählfunktion** liefern, sonst scheitert `semchunk`), unechter Embedder (Wortsack). Fixture `search_client`. |
| `tools/suche/prototyp.py` | Messprototyp (8 Varianten × 5 Suchen), Vorlage des Backends, bleibt unverändert. |
| `tools/suche/indexieren.py` | Echter Durchlauf mit dem Backend-Suchdienst und echtem BGE-M3. `--satz NAME:dokument.json:fragen.json` (mehrfach, gemeinsamer Index), `--db` Pflicht (nie `papermind.db`, bricht ab wenn die Datei existiert), `--fehler` zeigt verfehlte Fragen, meldet Zeiten, Hit@1, Recall@3, MRR, Dokument@1, auch **ohne Seitenbedingung**, und die Zahl der Chunks ohne Seite. |
| `requirements.txt` | `docling==2.157.0`, `docling-core==2.110.0`, `numpy>=2.0` festgeschrieben. |
| `docs/` und `README.md` | `architektur.md` (Abschnitt „Suche“ mit Einschränkungen), `api.md`, `entscheidungen.md` (14 bis 16), README-Einschränkung. |
| `ki/plaene/PLAN-M2-Chunking-Suche.md`, `PLAN-M2-Backend-Suche.md` | Pläne und Messergebnisse. Der zweite enthält die Advisor-Änderungen und die Messung mit den Verträgen. |

**Abweichungen vom Konzept (`ki/prompts/PROMPT-M2-Pipeline.md`), vom Nutzer nicht ausdrücklich bestätigt:** (1) Vektoren als BLOB mit numpy statt `sqlite-vec`
(0.1.x, bei wenigen tausend Chunks unnötig). (2) Chunks hängen an der **Upload-ID** (Eingang liegt vor Paperless; Paperless-ID über `uploads.paperless_doc_id`).
(3) Das `DoclingDocument` wird noch nicht als versionierte Datei gespeichert (gehört zum Leseschritt). (4) Route `/api/search` statt `/api/suche` (bestehende Routen sind englisch).

## Messungen
**Jobcenter-Briefe (10 echte Seiten, 3 Briefe, 26 Fragen mit Antwort + 3 ohne, Fragen von Claude nach Lesen des Textes geschrieben):**
Prototyp 512 Tokens, Tabellen Markdown, mit Überschriften, Vektor + FTS5-RRF: Hit@1 20/26, Recall@3 22/26, MRR 0,82 (nur Vektor 18/22/0,77).
Backend-Suchdienst: Hit@1 19/26, Recall@3 22/26, MRR 0,79. **Achtung:** Diese Messung teilte das Dokument mit `doc.filter(page_nrs=…)`, und das wirft Textstücke ohne Position
weg (Listenpunkte, Teile fetter Zeilen). Die Zahl ist damit leicht verfälscht und gehört neu gemessen (nach der Rahmen-Reparatur).
Trigram-FTS brachte nichts. Embedding 2 bis 3 s je 30 bis 60 Chunks, Chunking 0,01 bis 0,02 s je Seite (die „2:43 min“ des Prototyps waren Wartezeit, kein Chunking),
Suchanfrage 0,03 bis 0,07 s, erste Suche ca. 8 s (Modell laden).

**Zwei fremde Verträge** (privat, siehe Pfade; Fragen von Sonnet 5.5 unabhängig geschrieben, 12 je Dokument, 3 ohne Antwort):
- Fitnessvertrag `dok4` (11 Seiten, PDF mit Textschicht, zweispaltige AGB): Lesen 149 s (13,5 s je Seite, 4 parallel). Hit@1 2/9, Recall@3 5/9, MRR 0,43.
- Arbeitsvertrag `dok5` (7 Seiten, Handyfotos ohne Textschicht, Seite 3/4 sind Zweitfotos von 1/2, nur 3 von 17 Vertragsseiten): Lesen 67 s (9,5 s je Seite).
  Hit@1 5/9, Recall@3 6/9, MRR 0,61 (ohne Seitenbedingung 6/9 und 7/9), Dokument@1 0,78.
- Der gelesene Text enthält alle gesuchten Antworten: Die Fehler sind **Suchfehler**, keine Lesefehler.
- **Schwäche 1 (Suche):** Alltagssprache („auf Eis legen“, „Studiokarte verloren“, „Wie schnell komme ich raus?“) findet die Stelle schlecht. Der richtige Chunk lag im Vektor-Rang 7 bis 12, weil AGB, Widerruf
  und Datenschutz ähnliche Wörter enthalten. Reranker ist hier der übliche Hebel (ViDoRe-V3-Paper: textueller Reranker +13,2 NDCG@10).
- **Schwäche 2 (Rahmen):** 11 von 116 Chunks haben keine Seite und keinen Rahmen (alle ihre Textstücke ohne `prov`). Das kostet Treffer bei der Seitenprüfung und das Markieren auf dem Foto.
  Docling vergibt Blockrahmen absichtlich nur einmal (`chunk_utils`/`lightonocr_utils._add_html_fragment`, siehe Vorgänger-Übergabe).
- **Fragen ohne Antwort** lassen sich nicht erkennen: Top-Score 0,031 bis 0,033, genauso hoch wie bei Fragen mit Antwort.

**Vergleichstest für später (ViDoRe V3, ACL 2026):** Nutzer will die Technik später an einem veröffentlichten Test messen, aber erst wenn die Kette fertig ist. Datensatz `vidore/vidore_v3_hr`
(14 Dokumente, 1.110 Seiten, 1.908 Fragen, 318 deutsche, CC BY 4.0) liegt in `backend/data/testsets/vidore-v3-hr/` (475 MB, in `.gitignore`). Veröffentlicht (NDCG@10, alle Fragesprachen): BGE-M3 Text HR 42,4 / Schnitt 41,3;
bestes Textmodell Qwen3-Embedding-8B 51,0; bestes Bildmodell ColEmbed-3B-v2 59,8; Jina-v4 Text + zerank-2 Reranker 63,6 (+13,2). Dort liest NVIDIAs Extraktion, nicht LightOnOCR. Ein vollständiger Lauf mit eigenem Lesen wäre 4 bis 5 Stunden.

## Private Dateien (außerhalb des Projekts, nie nach Git, Inhalte nicht in Antworten wiederholen)
- Verträge: `/Users/abdullah/LokaleKI/daten/eigene/dok4/fitnessvertrag.pdf`, `dok5/arbeitsvertrag.pdf` (Kopien, Originale in `~/Downloads`). `dok1` bis `dok3` sind die Jobcenter-Briefe.
- Fragen: `/Users/abdullah/LokaleKI/ergebnisse/eigene/suche_fragen/` mit `dok4_fitnessvertrag__fragen__claude-sonnet-5-5__2026-12-13.json`, `dok5_arbeitsvertrag__…json`, `README.md`
  (Schema `<dok>_<name>__fragen__<autor>__<datum>.json`; Felder `art`, `frage`, `antwort`, `seiten`, `anker`). Neue Fragen von anderen Autoren so ablegen, damit man sie unterscheiden kann. Der Nutzer hat selbst noch keine Fragen geschrieben (das wäre der fairste Test).
- Lesen der Verträge: `/Users/abdullah/LokaleKI/ergebnisse/eigene/suche_tests/lauf_dok.py` (LightOnOCR-3 0.8B über Docling, 4 parallel, rendert PDF-Seiten auf 1600 px Höhe) →
  `suche_tests/lesen/dok4|dok5/` mit `dokument.json`, `seiten.pdf`, `seite_NN.png|md`, `ansicht.html`, `lesen.json`. Aufruf:
  `PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python <Skript> dok4=<pdf> dok5=<pdf>` aus dem Projektordner. Am Ende erscheint ein harmloser Aufräumfehler (`'NoneType' object has no attribute 'warning'`).
- Jobcenter-Messordner: `/Users/abdullah/LokaleKI/ergebnisse/eigene/ocr_vergleich_2026-12-08/` (`lesen/docling_lightonocr-3-0.8b/dokument.json`, `suche/fragen.json` mit 29 Fragen, `suche/suche_ansicht.html`).
- Echter Lauf mit den Verträgen:
  `PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.suche.indexieren --fehler --satz "fitnessvertrag:<dok4 dokument.json>:<dok4 Fragen>" --satz "arbeitsvertrag:<dok5 dokument.json>:<dok5 Fragen>" --db <neue Datei außerhalb des Projekts>`.
  Danach die DB wieder löschen (private Texte).

## Stolperstellen (gelernt, nicht wieder tappen)
- `doc.filter(page_nrs=…)` verliert alle Textstücke ohne Position. Nie zum Teilen eines einzelnen Dokuments nutzen.
- Der Parameter `max_tokens` von `HybridChunker` wirkt nicht, sobald ein Tokenizer übergeben wird. Die Grenze setzt der Tokenizer.
- LightOnOCR-3 über LM Studio: Modell `lightonocr-3-0.8b`, Docling-Vorlage `lightonocr3_08b`, `ApiVlmEngineOptions(API_LMSTUDIO, concurrency=4)`, `reasoning_effort: "none"`, Laden mit
  `lms load … --context-length 65536 --parallel 4`, danach `lms unload --all`. Ein Prozess mit `&` innerhalb eines Hintergrund-Bash-Aufrufs meldet sich sofort als „fertig“: auf das echte Ende mit Monitor warten.
- Markdown-Export je Seite verliert Stücke ohne Position: ganzes Dokument mit `page_break_placeholder` exportieren und aufteilen.
- Nicht `backend/.env` lesen. `grep` ist umgeleitet: in Skripten `/usr/bin/grep`. `python3.12` ist nicht im Pfad: `backend/.venv/bin/...`.
- Bash-`rm` mit nicht passendem Muster bricht in zsh den ganzen Befehl ab: Dateien einzeln löschen.

## Offen, mit dem Nutzer entscheiden (Reihenfolge-Empfehlung)
1. **Rahmen-Reparatur bauen** (jetzt begründet). Hülle um `docling.utils.lightonocr_utils._add_html_fragment`, ca. 25 Zeilen, einmal vor `conv.convert` setzen: merkt sich `len(doc.texts)`, ruft das Original,
   liest `data-bbox` des Fragments und gibt allen neuen Textelementen ohne `prov` diesen Rahmen (`x*Breite/1000`, `y*Höhe/1000`, Ursprung oben links). Listenpunkte bekommen den Rahmen der ganzen Liste, ein fettes Stück den seiner Zeile.
   Beleg im privaten Ordner `ocr_vergleich_2026-12-08/`: `test_box_huelle.py` (ohne Hülle 20 von 26 Elementen ohne Rahmen, mit Hülle 0). Docling-Version festschreiben (ist 2.157.0) und einen pytest, der bei verändertem Verhalten anschlägt.
   Für Backend: eigenes Modul, im Leseschritt aktivieren; auch in `lauf_dok.py` einbauen, dann Verträge und Jobcenter-Briefe **neu lesen und neu messen** (ca. 3,5 Minuten je Satz).
2. **Reranker testen** (`bge-reranker-v2-m3`, Download ca. 2,3 GB) auf die besten 20 Treffer; prüfen, ob er Alltagssprache verbessert und ob sein Score Fragen ohne Antwort abtrennt. Stelle in `SearchService.search` ist frei (zwischen Kandidaten und Rückgabe).
3. **Fragen vom Nutzer selbst** (8 bis 10 je Dokument, frei vom Foto, 2 bis 3 ohne Antwort), mehr Dokumente, mehrere Dokumenttypen im Bestand.
4. **Lesen an den Upload hängen** (größere Arbeit, vorher planen und prüfen lassen): Eingang im Backend → Lesen (Hintergrund, Fehler, Status) → `index_document`. Dazu `DoclingDocument` als Datei speichern. Dann Oberfläche (Suchfeld, Treffer auf dem Foto markieren; Gestaltung vorher mit dem Nutzer abstimmen).
5. Commit der Backend-Suche auf `m2-chunking-suche`, wenn der Nutzer es sagt.
6. Später: ViDoRe-V3-Vergleich mit fertiger Kette; Chunking der Docling-Ansicht; Gemma (Felder, nur auf Wunsch).

## Arbeitsweise, die der Nutzer will
- Erst Plan, dann **Advisor (Fable 5.2, Tool `advisor`) beurteilen lassen**, dann bauen, dann das Ergebnis vom Advisor prüfen lassen. Kritik des Advisors ehrlich weitergeben, auch eigene Fehler benennen.
- Nach jeder Änderung `backend/.venv/bin/pytest backend/tests -q` (aktuell 96 Tests, ca. 5 s). Neue Backend-Endpunkte und Fehlerfälle bekommen pytest-Tests.
- Zeiten sofort melden (s je Seite, Gesamtzeit, wie viele parallel). Seiten immer parallel lesen. Gemma nur auf Wunsch. Subagenten günstig (Sonnet/Haiku) für einfache Arbeit, Opus nur für Prüfungen.
- Bei Gestaltung und allem, was Paperless verändert, vor dem Bauen fragen. Musterbescheide in Paperless (IDs 1 bis 4) nicht ändern. Screenshots lieber vom Nutzer erbitten.
- README und `docs/` aktuell halten, Attrappen und Einschränkungen ehrlich nennen. Code englisch, Kommentare, UI-Texte, Fehlermeldungen und Commit-Messages deutsch.
