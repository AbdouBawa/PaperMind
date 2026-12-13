# Übergabe: M2, Lesen am Upload, Chat, Suche in der App, ViDoRe-Vergleich (Stand 2026-12-13, Branch `m2-chunking-suche`)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf Deutsch, kurz, in einfachen Worten. Lies zuerst `AGENTS.md`, dann diese Datei.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-Such-Auswertung-Reranker.md`. Zahlen: `docs/messungen.md`, ViDoRe ausführlich: `docs/test-vidore-v3.md`.
**Nichts aus dieser Sitzung ist committet** (letzter Commit `0ed271b`). Commit und Push nur auf Anweisung.

## Was in dieser Sitzung passiert ist
1. **Recherche** zu Rerankern und Embeddings 2026 (TREC RAG 2026, neue Modelle wie Querit-Reranker-4B, jina-v3.5). Ergebnis:
   BGE-M3 und bge-reranker-v2-m3 sind weiter üblich, kein Wechsel nötig. Qwen3-Reranker-4B/8B für die App zu langsam.
2. **gte-multilingual-reranker-base** gemessen: 0,58 s je Suche. Qualität **nicht bewertet**: Der Richter-Agent durfte im
   Auto-Modus nicht in `/Users/abdullah/LokaleKI/auswertung/laeufe/` schreiben, seine Meldung passte nicht (60 statt 54 Paare),
   verworfen (76k Tokens ohne Ergebnis). Nutzer entschied: bge bleibt.
3. **Gebaut (Backend):**
   - Reranker `BAAI/bge-reranker-v2-m3` ist Standard (`RERANKER_MODEL`).
   - `services/reading.py` (`LmStudioReader`: PDF/Bild → Seiten 1600 px → Docling-VLM mit LightOnOCR-3 0.8B, 4 parallel; EXIF-Drehung,
     Transparenz auf Weiß), `services/reading_queue.py` (ein Hintergrund-Thread, Eingang `backend/data/eingang/<upload_id>/`,
     Tabelle `lesestand` mit wartet/liest/fertig/fehler, Neustart reiht neu ein, leeres Dokument = Fehler „Kein Text erkannt“).
   - `POST /api/uploads` legt nach Paperless die Datei in den Eingang und reiht ein. `read_status` usw. an allen Upload-Antworten.
   - `POST /api/uploads/{id}/read`: liest ältere Uploads nach (holt Original aus Paperless, ändert dort nichts). Kein Knopf dafür.
   - `POST /api/chat` (`services/chat.py`): Suche Top 5 mit Reranker → nummerierte Abschnitte **mit Überschriften** →
     `qwen/qwen3.5-9b` in LM Studio (`reasoning_effort: none`) → Antwort mit `[n]`. Leerer Index → feste Antwort ohne Modell, LM Studio aus → 503.
   - `GET /api/search` liefert zusätzlich `filename` und `paperless_doc_id`.
   - Fehler behoben: leere Chunk-Liste ließ `replace_for_upload` abstürzen (FTS-Insert mit leerer Liste).
4. **Gebaut (Oberfläche):** Chat-Seite echt mit Umschalter „Fragen / Suchen“ (statt eigenem Reiter, Nutzer weiß das), Quellen mit Link;
   Upload-Zeile zeigt „Wird gelesen / Durchsuchbar / Nicht durchsuchbar“. **Noch nicht im Browser bei 1280/375 px angesehen.**
5. **Durchsicht** durch den Agenten `reviewer`, 9 Funde. Behoben: Thread stirbt nicht mehr, 0 Abschnitte = Fehler, Fehler beim Ablegen im
   Eingang, Handyfotos. Offen: Lesen läuft weiter, wenn Paperless den Import später ablehnt (Duplikat); Reranker-Download ohne Netz
   gibt 500 ohne deutsche Meldung; Upload-Seite fragt ohne Zeitlimit nach; kein Knopf „erneut lesen“; `stop()` wartet nicht auf den Thread.
6. **Echt durchgespielt:** Testrechnung (FATURA) über die App hochgeladen (Paperless-ID 8, Präfix `[PaperMind-Test]`), gelesen in 23,6 s,
   Chat 1,2 bis 1,8 s (erste Frage 6 bis 16 s). Nutzer testete eigene Dokumente: **Fehler** „Note nicht gefunden“ hatte zwei Ursachen
   (Dokument vor dem Umbau hochgeladen, also nie gelesen; Überschriften fehlten im Chat-Prompt), beide behoben, Antwort danach richtig.
   Nachgelesen: Uploads 2, 3, 4 (7 bis 35 s).
7. **ViDoRe V3 HR** (ACL 2026, 1.110 Seiten, 1.908 Fragen, CC BY 4.0) mit `backend/tools/vidore/vidore_hr.py` gemessen, Eichung trifft
   das Paper genau (BGE-M3 ganze Seite 42,4). PaperMind: Vektor 44,5; gemischt 39,4 (Englisch 54,3, Deutsch 37,7, Stichwortsuche hilft nur
   bei gleicher Sprache); **gemischt + Reranker, deutsche Fragen 49,2** (Paper: bestes Textmodell 51,0, Spitze 63,6). 22 min, keine Tokens.

## Stand
- Tests: **119 Backend** (`backend/.venv/bin/pytest backend/tests -q`), **55 Frontend**, typecheck und build grün.
- Läuft evtl. noch: Paperless (Docker), Backend :8001, Oberfläche auf **:5174** (Port 5173 belegt die Lern-App des Nutzers, nicht beenden),
  LM Studio mit `lightonocr-3-0.8b` und `qwen/qwen3.5-9b`.
- Plan dieser Sitzung: `ki/plaene/PLAN-M2-Chat-Suche-Anbindung.md`. Doku angepasst: README, `docs/api.md`, `architektur.md`, `design.md`,
  `tests.md`, `messungen.md` (Abschnitte 3a und 5), `docs/test-vidore-v3.md`, `backend/data/testsets/README.md`.

## Offen, mit dem Nutzer entscheiden (Vorschlag in dieser Reihenfolge)
1. **Commit** des Stands auf `m2-chunking-suche` (nur auf Anweisung, Commit-Message deutsch „Backend: …“/„Frontend: …“).
2. **KI-Extraktion des Typs** mit Messung gegen `uploads.gewaehlter_typ` (Übungsblatt: „Tests, wann die KI falsch liegt“). Modell:
   `qwen/qwen3.5-9b` (läuft schon). **Kein Gemma ohne Anweisung.**
3. Danach Absender, Datum, Betrag, Fristen; **Prüfen** mit echten Daten statt `reviewSamples.ts`; Rückschreiben nach Paperless erst nach Prüfung
   (vorher fragen, Paperless-API am Schema prüfen, Musterbescheide 1 bis 4 nie ändern).
4. Oberfläche im Browser ansehen (Screenshots vom Nutzer erbitten), Knopf „Für Suche lesen“ für ältere Uploads.
5. Testdaten für die Abgabe klären (ViDoRe CC BY 4.0, FATURA und RealDoc Rechte teils offen).
6. Optional: ViDoRe-Reranker über alle 6 Sprachen (45 bis 60 min), Fragen umformulieren/HyDE erst messen, dann bauen.

## Arbeitsweise, die der Nutzer will
- Plan → Advisor prüfen lassen → bauen → Ergebnis vom Advisor prüfen lassen. Kritik ehrlich weitergeben.
- Zeiten sofort melden. Vor jedem Richter-Lauf neue Paare und Tokens nennen. Token-Budget knapp, Subagenten sparsam.
- `backend/.env` nie lesen. Private Daten bleiben unter `/Users/abdullah/LokaleKI/`, Inhalte eigener Dokumente nicht in Antworten wiederholen.
- Gestaltung und alles, was Paperless verändert, vorher fragen. Commit und Push nur auf Anweisung.
- Subagenten im Auto-Modus dürfen evtl. nicht unter `/Users/abdullah/LokaleKI/` schreiben: vor einem Richter-Lauf klären.
