# Plan: Chunks und Suche (M2), Stand 2026-12-13, vom Nutzer noch nicht freigegeben

Kette: Foto → LightOnOCR-3 0.8B über Docling (`DoclingDocument`) → `HybridChunker` → Embedding (BGE-M3) → SQLite → Suche.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-OCR-Docling.md` (Nachtrag 2026-12-13).

## Probelauf auf den 10 echten Seiten (nur Chunking, nichts neu gelesen)
Skript: `chunk_probe.py` im Scratchpad der Sitzung, Tokenizer `BAAI/bge-m3`, `merge_peers=True`.

| max_tokens | Chunks | Chunks ohne Rahmen | Tokens min / Median / max |
|---|---|---|---|
| 256 | 59 | 0 | 41 / 214 / 256 |
| **512** | **33** | **0** | 21 / 350 / 511 |
| 1024 | 24 | 0 | 62 / 395 / 1006 |

- **Jeder Chunk hat mindestens einen Rahmen**, obwohl einzelne Listenpunkte und fette Teilstücke keinen haben.
  Die Hülle um `_add_html_fragment` ist für Suche und grobes Markieren (Chunk-Ebene) also nicht nötig. Zurückgestellt,
  bis genaues Markieren je Element gebraucht wird.
- Auffällig: Der erste Chunk (Briefkopf) hat keine Überschrift und enthält Rauschen („QR code“, Frankiervermerk).
  Fußzeilen wie „Dienstgebäude … Telefon …“ landen in Chunks, weil Docling sie nicht als Fußzeile erkannt hat.
  Manche Überschriften-Ketten sind schief (z. B. „Rechtsbehelfsbelehrung“ unter „Kranken-, Pflege- …“), weil das
  Modell die Ebenen der Überschriften nicht sicher setzt.

## Was die Recherche sagt (Kurzfassung)
- Chunker und Embedding-Modell sollen **denselben Tokenizer** nutzen. Ins Embedding geht `chunker.contextualize(chunk)`
  (Überschriften-Kette plus Text), nicht nur `chunk.text`.
- Üblich sind 512 bis 1024 Tokens. Zu kleine Chunks entstehen an Überschriftengrenzen, `merge_peers` hilft dort nicht.
- Seite und Rahmen als Zusatzangaben am Chunk speichern und mit dem Treffer zurückgeben. Nullpunkt der Rahmen vor dem
  Zeichnen prüfen.
- Für eine kleine lokale App: SQLite mit `sqlite-vec` (Vektoren) plus FTS5 (Stichwörter, BM25), Ergebnisse per
  Reciprocal Rank Fusion (k = 60) mischen. Stichwortsuche fängt genaue Begriffe (Aktenzeichen, Beträge, „Widerspruch“),
  die Vektorsuche fängt Umschreibungen.

## Vorschlag zur Umsetzung
1. **Prototyp privat, außerhalb des Projekts** (im Messordner): Chunks der 10 Seiten als HTML zeigen (Text,
   Überschriften-Kette, Seite, Rahmen auf dem Foto), BGE-M3-Embeddings berechnen, 8 bis 10 deutsche Testfragen stellen
   und prüfen, ob der richtige Chunk unter den ersten 3 ist. Vektorsuche allein gegen hybrid vergleichen. Zeit melden.
2. **Einstellungen festlegen:** `max_tokens=512` als Start (Median 350 Tokens, ein Bescheid-Abschnitt passt meist in
   einen Chunk). Rauschen wie „QR code“ vor dem Chunking entfernen.
3. **Backend** (erst nach dem Prototyp):
   - `services/chunking.py`: `DoclingDocument` → Chunks (Text, Kontexttext, Überschriften, Seiten, Rahmen 0–1 mit
     Ursprung oben links, doppelte Rahmen entfernt).
   - `services/embedding.py`: BGE-M3 aufrufen, Vektoren normalisieren.
   - `db/`: neue Tabellen `chunk` (mit Dokument-ID, Seite, Rahmen als JSON), FTS5- und `sqlite-vec`-Tabelle.
     Nur neue Tabellen, deshalb muss `papermind.db` nicht gelöscht werden.
   - `GET /api/suche?q=…`: Treffer mit Dokument, Seite, Rahmen und Textausschnitt.
   - pytest mit einem kleinen festen `DoclingDocument` (Chunking) und gestelltem Embedding (Suche, Fehlerfälle).
   - Neue Pakete (`sqlite-vec`, `transformers` für den Tokenizer) in `requirements.txt`, Docling-Versionen festschreiben.
4. **Oberfläche** (später, Gestaltung vorher absprechen): Suchfeld, Trefferliste, Treffer auf dem Seitenbild markieren.

## Offene Entscheidungen für den Nutzer
- Wo läuft BGE-M3? Auf dem Mac (LM Studio oder Ollama) oder über Ollama auf dem Windows-PC (dort schon vorhanden).
- Vektorsuche allein oder hybrid mit FTS5? Empfehlung: hybrid, die Entscheidung fällt nach dem Prototyp.
- Erst den Prototyp (Schritt 1) oder direkt ins Backend? Empfehlung: erst Prototyp.
