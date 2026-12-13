# Übergabe: M2, blinde Such-Auswertung und Reranker (Stand 2026-12-13, Branch `m2-chunking-suche`)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf Deutsch, kurz, in einfachen Worten. Lies zuerst `AGENTS.md`, dann diese Datei.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-Suche-Backend.md` (Bau der Suche). Alle Zahlen: `docs/messungen.md`.
Der Nutzer hat **wenig Token-Budget**: Subagenten sparsam, Sonnet für Fragen und Richter, vor jedem Richter-Lauf die Zahl der neuen Paare nennen.

## Was in dieser Sitzung passiert ist
1. **Prüfung der Vorgänger-Sitzung:** sauber gebaut, ein echter Fehler: `build_match_query` nutzte `casefold` (ß → ss, FTS5 behält ß).
   Behoben mit `lower()` und Test. Commit `124f358` sichert den Stand davor (Backend-Suche, 96 Tests).
2. **Blinde Such-Auswertung gebaut** (`backend/tools/suche/`, Erklärung in dessen `README.md`):
   - Fragen schreibt ein frischer Sonnet-Agent **nur aus den Seitenbildern** (Prompt `prompts/fragen_schreiben.md`), eingefroren per SHA-256.
   - Suche in 6 Arten (gemischt, Vektor, Stichwort × alle Dokumente / nur eigenes Dokument), plus je Reranker eine Art.
   - Ein frischer Sonnet-Richter beurteilt je Paar (Frage, Soll-Antwort, Abschnitt), ob der Abschnitt die Antwort belegt (Prompt `prompts/richter.md`),
     ohne Rang und Suchart. Treffer zählt nur im richtigen Dokument. Kennzahlen Hit@1, Recall@3/5, MRR@5.
   - **Zwischenspeicher der Urteile** (`/Users/abdullah/LokaleKI/auswertung/urteile_zwischenspeicher.json`, Schlüssel = Hash aus Frage,
     Soll-Antwort, Abschnittstext): Ein neuer Lauf richtet nur neue Paare. Nachgeprüft: Grundlinie im zweiten Lauf identisch.
   - `indexieren.py` gelöscht (liegt in `124f358`), ersetzt durch `auswertung.py`.
3. **Neu gelesen und gemessen:** 5 Dokumente (3 Jobcenter-Briefe alle 21 Seiten, Fitness- und Arbeitsvertrag), 39 Seiten in 503 s
   (LightOnOCR-3 0.8B, 4 parallel, 9,5 bis 14,5 s je Seite), 185 Chunks, 72 Fragen (53 mit, 19 ohne Antwort).
4. **Reranker gebaut** (`backend/app/services/reranking.py`, `SearchService(..., reranker=None)`, Einstellung `RERANKER_MODEL`, **Standard aus**):
   ordnet die 20 besten RRF-Kandidaten neu, Eingabe `embed_text` (mit Überschriften), Tests mit unechtem Reranker. 102 Tests grün.
5. **Recherche** zu aktuellen Rerankern (Sonnet-Agent, nur Herstellerangaben, kein unabhängiger deutscher Vergleich), Ergebnis unten.

## Ergebnisse (Details und Grenzen in `docs/messungen.md`)
| gemischt, über alle Dokumente (von 53) | Hit@1 | Recall@3 | Recall@5 | Zeit je Suche |
|---|---|---|---|---|
| ohne Reranker | 31 | 39 | 41 | 0,07 s |
| + bge-reranker-v2-m3 | 35 | 47 | 49 | 1,37 s |
| + Qwen3-Reranker-0.6B | 41 | 44 | 48 | 4,57 s |
- Schwäche ohne Reranker: Alltagssprache (9/20 Hit@1) und ähnliche Dokumente (kurzer Brief dok2 verdrängt). 11 von 12 Fehlern sind Suchfehler,
  und bei 11 von 12 stand der Beleg schon unter den 20 Kandidaten. Reranker hilft genau dort (bge 16 besser / 5 schlechter, Qwen 15 / 3).
- Rang 1: nur Qwen richtig 9, nur bge richtig 3, beide 32, keiner 9.
- Fragen ohne Antwort: Reranker-Score trennt nur grob (AUC etwa 0,7 zwischen „erster Treffer richtig“ und „falsch oder ohne Antwort“).
- Kleine Chunks: 32 von 185 unter 60 Tokens, fast alle in Verträgen (jede §-Überschrift startet einen Chunk, HybridChunker fügt nie über
  Überschriften zusammen). Tabellen-Chunks tragen ihren Zeitraum nicht. 13 Chunks ohne Seite/Rahmen.
- Richter-Aufwand: erster Lauf rund 660k Tokens (677 Paare, 5 Richter), Reranker-Lauf rund 146k (149 neue Paare, 1 Richter). Fragen-Schreiber rund 370k.
- `tomaarsen/Qwen3-Reranker-0.6B-seq-cls` verworfen (kaum schneller, andere Ergebnisse).

## Recherche: Kandidaten für den nächsten Reranker-Test
| Modell | Größe | Lizenz | Notiz |
|---|---|---|---|
| `Qwen/Qwen3-Reranker-4B` | 4B, ca. 8 GB | Apache 2.0 | laut Hersteller MMTEB-R 72,7 (0.6B: 66,4); geschätzt 15 bis 25 s je Suche |
| `Alibaba-NLP/gte-multilingual-reranker-base` | 0,3B | Apache 2.0 | schnell, über 70 Sprachen; ohne trust_remote_code erst ab transformers 5.18 (venv hat 5.27) |
| `zeroentropy/zerank-2` | 4B | Apache 2.0 (früher CC BY-NC, vor Veröffentlichung prüfen) | beste Herstellerwerte, nur Englisch dokumentiert |
| `jinaai/jina-reranker-v3.5` | 0,6B | CC BY-NC, trust_remote_code | nur als Qualitätsvergleich, passt nicht zu öffentlichem Projekt |
Nicht weiter: mxbai-rerank-v2 (schwach mehrsprachig), Ettin (nur Englisch), bge-v2.5-gemma2 (9B), Qwen3-Reranker-8B.

## Offen, mit dem Nutzer entscheiden
1. **Weitere Reranker testen** (Vorschlag: gte-multilingual-reranker-base, Qwen3-Reranker-4B, zerank-2 in einem Lauf). Vorher Download-Größe und
   Zahl der neuen Richter-Paare nennen. Der Nutzer entscheidet in der nächsten Sitzung, ob das oder etwas anderes.
2. Welcher Reranker in die App (`RERANKER_MODEL`), Abwägung Qualität gegen Wartezeit. Ggf. 10 statt 20 Kandidaten messen.
3. Kleine Chunks zusammenlegen (unter ca. 100 Tokens mit Nachbarn), Tabellen-Chunks mit Zeitraum: **eigener** Lauf, nicht mit Reranker mischen.
4. Rahmen-Reparatur (Hülle um `_add_html_fragment`, siehe Vorgänger-Übergabe).
5. Tempo für viele Dokumente (Nutzer denkt an 500 bis 1000 Dokumente und eine öffentliche Version als Gegenstück zu Paperless-AI):
   Textschicht nutzen, schneller Leser (Apple Vision 4 s/Seite) zuerst und Vision-Modell nur bei Bedarf, Leser austauschbar.
   Hochrechnung heute: 3.000 Seiten × 13 s ≈ 11 Stunden.
6. LLM, das die Suche als Werkzeug nutzt (RAG mit Antwort, Chat): gibt es noch nicht, möglicher nächster großer Baustein. Nicht ungefragt bauen.
7. Lesen an den Upload hängen (Eingang → Lesen → `index_document`), dann Oberfläche.

## Aufrufe
- Ablauf: Kopf von `backend/tools/suche/auswertung.py`. Neuer Reranker-Lauf:
  `PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.suche.auswertung suchen --reranker <HF-ID> [--reranker …]`,
  dann `… richter <lauf>` (nennt neue Paare), Richter-Subagent(en) mit `prompts/richter.md`, dann `… bericht <lauf>`.
  Ein Lauf mit 2 Rerankern dauerte 14 min (Qwen 0.6B langsam). Lange Läufe im Hintergrund starten.
- Läufe: `/Users/abdullah/LokaleKI/auswertung/laeufe/2026-12-13_1357` (Grundlinie), `2026-12-13_1421` (mit bge und Qwen 0.6B).
- Private Daten bleiben unter `/Users/abdullah/LokaleKI/auswertung/` (Dokumente, gelesener Text, Fragen, Läufe). Inhalte nicht in Antworten wiederholen.

## Arbeitsweise, die der Nutzer will
- Plan, Advisor (Fable 5.2) beurteilen lassen, bauen, Ergebnis vom Advisor prüfen lassen. Kritik ehrlich weitergeben.
- Zeiten sofort melden, Seiten parallel lesen, kein Gemma ohne Anweisung. Commit und Push nur auf Anweisung. `backend/.env` nie lesen.
- Token-Schätzungen ehrlich nennen und danach die echte Zahl.
