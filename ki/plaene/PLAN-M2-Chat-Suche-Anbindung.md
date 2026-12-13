# Plan: Lesen am Upload, Suche und Chat vorführbar (M2, 2026-12-13)

Ziel: in wenigen Stunden vorführen, dass PaperMind eine Suche und einen Chat über die eigenen Dokumente hat.
Alles KI-seitige im Backend, lokal (LM Studio, Port 1234). Kein Gemma.

## Ist-Stand
- `SearchService.index_document(upload_id, doc)` und `GET /api/search` gibt es (102 Tests). Reranker aus.
- Lesen (LightOnOCR-3 0.8B über Docling, LM Studio) gibt es nur im Messwerkzeug `backend/tools/suche/ocr_lesen.py`.
- Upload geht direkt an Paperless. Nichts wird indexiert. Chat-Seite ist eine Attrappe.
- Rechner: 32 GB RAM. LM Studio hat u. a. `lightonocr-3-0.8b`, `qwen/qwen3.5-9b`, `qwen/qwen3-30b-a3b-2507`.

## Bauschritte (Reihenfolge = Wichtigkeit für die Vorführung)
1. **Reranker an:** Standard `RERANKER_MODEL=BAAI/bge-reranker-v2-m3` in `config.py` (gemessen: Recall@3 47/53, 1,4 s).
2. **Lesedienst** `services/reading.py`: Datei (PDF oder Bild) → Seiten auf 1600 px → Docling-VLM über LM Studio
   (Code aus `ocr_lesen.py` übernommen, 4 Seiten parallel). Kein `unload --all`: Das Chat-Modell darf geladen bleiben.
   Schnittstelle `Reader.read(content, filename) -> DoclingDocument`, damit Tests einen unechten Leser einsetzen.
3. **Lesen nach dem Upload:** Nach erfolgreicher Weitergabe an Paperless startet ein Hintergrund-Thread
   (eine Warteschlange, ein Dokument nach dem anderen): lesen → `index_document(upload.id, doc)`.
   Stand in **neuer Tabelle** `lesestand` (upload_id, status `wartet|liest|fertig|fehler`, seiten, sekunden, fehler).
   Neue Tabelle statt neuer Spalte: `create_all` legt sie an, `papermind.db` muss nicht gelöscht werden.
   Datei bleibt bis zum Lesen in `backend/data/eingang/<upload_id>/` (nicht eingecheckt).
   `UploadOut` bekommt `read_status` (aus der neuen Tabelle). Beim Neustart: `wartet`/`liest` erneut einreihen.
4. **Chat** `POST /api/chat {question}` → Suche (Top 5, mit Reranker) → Prompt an LM Studio (OpenAI-kompatibel,
   `CHAT_MODEL`, Standard `qwen/qwen3.5-9b`) mit nummerierten Abschnitten → Antwort mit Quellen `[1]`.
   Anweisung: nur aus den Abschnitten antworten, sonst „steht nicht in den Dokumenten“.
   Antwort `{answer, sources: [{n, upload_id, filename, paperless_doc_id, pages, text}]}`. Kein Verlauf (eine Frage, eine Antwort).
   Fehler: LM Studio nicht erreichbar → 503 mit deutscher Meldung. Ohne indexierte Dokumente: Hinweis statt LLM-Aufruf.
5. **Tests (pytest):** Chat mit unechtem LLM (Antwort, Quellen, leerer Index, LLM-Fehler 503), Lesestand mit unechtem Leser
   (fertig, fehler, Neustart), Upload setzt `read_status`. Bestehende 102 bleiben grün.
6. **Oberfläche** (Skill `frontend-schlicht`, Stil Karteikarte, vorher Entwurf zeigen):
   Chat-Seite echt (Eingabe, Antwort, Quellen mit Link zum Dokument), Suche als Umschalter „Fragen / Suchen“ auf der Chat-Seite
   (statt eigenem Reiter: kein sechster Reiter in der Handy-Leiste, keine neue Kartenfarbe),
   beim Upload Anzeige „wird gelesen / durchsuchbar“.
7. **Echt durchspielen:** ein Testdokument hochladen (Präfix `[PaperMind-Test]`), Lesezeit melden, Suche und Chat fragen.
8. **Doku:** README, `docs/api.md`, `docs/architektur.md`, `docs/messungen.md` (gte: 0,58 s je Suche, Qualität nicht bewertet,
   Richter-Lauf scheiterte am Schreibrecht).

## Bewusst weggelassen
Textschicht-Vergleich, KI-Extraktion der Felder, Prüfen mit echten Daten, Chat-Verlauf, Streaming, Nachindexieren alter Uploads.

## Risiken
- Lesen dauert etwa 13 s je Seite (4 parallel). Vorführung mit kurzem Dokument.
- Speicher: LightOnOCR + BGE-M3 + bge-Reranker + Qwen 9B gleichzeitig, etwa 12 bis 14 GB, passt in 32 GB.
- Qwen3.5 denkt eventuell erst nach („thinking“): Anfrage mit `reasoning_effort: none` bzw. Denkteil abschneiden.
