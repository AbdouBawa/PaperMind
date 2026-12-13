# Übergabe: M2, Ergebnis der Prüfung und des Leser-Vergleichs (Stand 2026-12-08)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf Deutsch und kurz, in einfachen Worten (er hat keine Erfahrung mit
Python-Backends). Lies zuerst `AGENTS.md`, dann diese Datei. Ältere Übergabe: `ki/uebergabe/UEBERGABE-Meilenstein2.md`.

## Kurz
- Gebaut ist nur ein **Messskript** (`backend/tools/messen/`), noch nichts im Backend der App. Nichts davon ist committet.
- Branch `m2-weg-b` (es gibt auch `m2-ki-pipeline` und `main`). Commit und Push nur auf Anweisung.
- Eine unabhängige Prüfung hat das Messskript als **„mit Fehlern, aber tragfähig“** bewertet. Der damalige Vergleich
  A gegen B war **nicht verwendbar** (siehe unten).
- Danach wurde auf **10 echten Seiten des Nutzers** (Jobcenter-Bescheide, privat) neu gemessen. Ergebnis: Ein kleines
  OCR-Modell liest, Gemma versteht. **Sieger beim Lesen: LightOnOCR-2** (52 von 52 Feldern).
- Am 2026-12-08 wurden die Pakete im venv aktualisiert (Docling 2.157.0, mlx-vlm 0.8.4, FastAPI 0.165.2, httpx 0.29.0,
  transformers 5.27.0). 71 Backend-Tests grün, Docling mit Apple Vision läuft. Stand vorher:
  `uv pip freeze` liegt nicht im Projekt, bei Problemen einzelne Pakete zurücksetzen.

## Begriffe (so erklärt man es dem Nutzer)
- **Lesen**: Foto wird zu Text (OCR-Modell). **Verstehen**: Gemma füllt aus dem Text Felder (Datum, Beträge, Fristen).
- **Docling** baut aus dem Gelesenen ein strukturiertes Dokument (`DoclingDocument`: Überschrift, Absatz, Tabelle,
  Seite, Position). **Danach** zerteilt der `HybridChunker` (Teil von Docling) es in Chunks. Docling ist nicht „statt Chunking“.
- Zwei Wege nach dem Lesen: **Felder** (Gemma, dann Prüfen im Code, dann Mensch, dann Paperless) und **Suche**
  (Chunks, Embedding BGE-M3, SQLite-Index, später). Plan des Nutzers: Whiteboard https://claude.ai/artifact/GBC4wyfNFNq4Lx4DimDqfX

## Ergebnis auf 10 echten Seiten (52 Felder, Felder holt immer Gemma 4 26B heraus)

| Leser | Größe | Felder richtig | Wert steht im gelesenen Text | s je Seite |
|---|---|---|---|---|
| LightOnOCR-2 1B (LM Studio, GGUF Q8) | 1,1 GB | 52 | 52 | 25 (12 bei 4 parallel) |
| Qwen3.5 9B (liest Bild) | 6 GB | 52 | 52 | 48 |
| PaddleOCR-VL 1.8 (nur Lesemodell, ohne Layout-Stufe) | 1,8 GB | 50 | 52 | 14 |
| Gemma 4 26B liest Bild selbst | 15,6 GB | 48 | 50 | 56, 2 Wiederholungsschleifen |
| GLM-OCR | 1,4 GB | 44 | 45 (lässt Briefkopf weg) | 14 |
| Weg A: Docling + Apple Vision (`ocrmac`) | – | 42 | 51 | 4 |
| Granite-Docling 258M | 0,3 GB | 34 | 39 | 19 |

Schlüsse (Tendenz aus 10 Seiten eines Absenders, kein Beweis):
- **Engpass ist der Aufbau des gelesenen Textes, nicht die Buchstaben.** Weg A liest 51 von 52 Werten richtig ab, trennt
  aber Beschriftungen von Beträgen. Gemma ordnet dann falsch zu (9 Fehler, 6 davon nicht als unsicher markiert).
  Leser mit echten Tabellen (LightOnOCR-2 gibt HTML-Tabellen aus) führen zu 52/52.
- **Gemma soll nicht selbst lesen**: Es verändert Wörter („betreffende“ statt „betroffene“, „EGPV“ statt „EGVP“) und
  liest Ziffern falsch (1.854,24 statt 1.654,24). Die Prüfung gegen den OCR-Text hat diese Ziffern abgefangen.
- PaddleOCR: Die 2 Fehler kommen von seinem Tabellenformat (`<fcel>…<nl>`), nicht vom Lesen. Ein Umwandler würde helfen.
- Paralleles Lesen (LM Studio `lms load <modell> --parallel 4`) halbiert die Zeit je Seite. Vorschlag des Nutzers, gut so:
  **Phase 1** alle Dokumente lesen und als `DoclingDocument` speichern, **Phase 2** erst dann Gemma.
- Die Prüfung „Wert steht im OCR-Text von Weg A“ schickt auch richtige Werte nach „Prüfen“ (12 von 52 bei LightOnOCR-2),
  weil Weg A selbst Fehler hat. Idee: Zwei verschiedene Leser gegeneinander prüfen.

## Wichtigster nächster Schritt
**LightOnOCR-3 über Docling einbinden.** Das installierte Docling hat fertige Vorlagen `lightonocr3_08b` und `lightonocr3_4b`
(VLM-Pipeline, Antwortformat `LIGHTONOCR_MARKDOWN`, liefert ein `DoclingDocument` mit Seite und Position je Block).
Damit ist die offene Frage „Wie kommt der Text des Lesers sauber in Docling?“ gelöst. Zu klären, nicht raten:
läuft die Vorlage auf dem Mac (MLX oder Transformers auf MPS) oder über LM Studio (`ApiVlmOptions`, OpenAI-kompatibel, Port 1234,
Option `concurrency`), und ist LightOnOCR-3 auf denselben 10 Seiten mindestens so gut wie LightOnOCR-2.
Quellen im venv: `docling/.agents/skills/docling/references/cli.md`, `docling/datamodel/stage_model_specs.py`,
`docling/utils/lightonocr_utils.py`, `docling/datamodel/pipeline_options_vlm_model.py`.

## Aufträge des Nutzers für die nächste Sitzung (recherchieren, nicht raten, Quellen nennen)
1. **LightOnOCR-3 beschaffen und testen.** Der Nutzer will die neuere Version von LightOnOCR haben. Klären: welche Größe
   (0.8B, 1B, 4B) passt, gibt es eine offizielle GGUF- oder MLX-Fassung für LM Studio, oder läuft sie besser über die
   Docling-Vorlage. Danach auf denselben 10 Seiten messen und ihm beantworten: **Ist sie genauer und ist sie schneller**
   als LightOnOCR-2 (25 s je Seite, 12 s bei 4 parallel, 52/52)?
2. **Für jedes getestete OCR-Modell prüfen, ob es eine aktuellere Version gibt**, die er nutzen könnte:
   LightOnOCR (2 → 3?), PaddleOCR-VL (getestet 1.8), GLM-OCR, Granite-Docling, Qwen3.5 (VL). Je Modell: neueste
   Version, Datum, Größe, Lizenz, läuft es auf dem Mac (LM Studio / MLX / Docling-Vorlage).
3. **Für jedes Modell prüfen, welche Modi und Erweiterungen es hat**, zum Beispiel:
   PaddleOCR-VL hat Aufgaben-Prompts (`OCR:`, `Table Recognition:`, `Formula Recognition:`, `Chart Recognition:`) und
   eine Layout-Stufe (PP-DocLayoutV4). Getestet wurde nur `OCR:` ohne Layout-Stufe. GLM-OCR hat ebenfalls
   `Table Recognition:`. Klären, ob ein Tabellen-Modus die Fehler bei Tabellen behebt, und ob es Ausgaben mit
   Positionen (Boxen) gibt, die Docling übernehmen kann.
4. Ergebnis dem Nutzer als kurze Tabelle zeigen und eine Empfehlung geben. Erst danach messen, Modelle nur nach
   seiner Zustimmung herunterladen.

## Testdaten und Skripte (privat, außerhalb des Projekts)
- Ordner: `/Users/abdullah/LokaleKI/ergebnisse/eigene/ocr_vergleich_2026-12-08/`. Der Nutzer hat erlaubt, seine Scans dafür
  zu benutzen. Inhalt: `loesungen.json` (52 Soll-Werte, von Hand vom Foto abgelesen), `bilder/` (die 10 Seiten),
  `lesen/eigene/*.txt` (Texte je Leser, Kürzel A, B=Granite, G=Gemma, GLM, LON, Q35, PAD), `felder*.json` (jedes Feld mit
  Wert und Bewertung), `zeiten*.json`, `vergleich.html` (Vergleichsseite für den Nutzer, nur lokal öffnen).
- Skripte: `lauf_eigene.py` (Weg A, Granite, Gemma liest), `lauf_leser.py [Modellname]` (LightOnOCR-2, GLM-OCR,
  Qwen3.5 9B, PaddleOCR-VL über LM Studio). Sie nutzen `backend/tools/messen/` unverändert. Aufruf mit
  `PYTHONDONTWRITEBYTECODE=1 /Users/abdullah/PaperMind/backend/.venv/bin/python lauf_leser.py <Name>` aus diesem Ordner.
- Nichts davon ins Projekt oder nach Git kopieren, nichts davon veröffentlichen. Namen und Beträge daraus nicht in Antworten wiederholen.
- Ausgewählt sind 10 von 21 Seiten: dok1 Seiten 1, 2, 3, 4, 7; dok2 Seiten 1, 3; dok3 Seiten 1, 2, 5.

## Modelle in LM Studio
`google/gemma-4-26b-a4b` (Felder), `lightonocr-2-1b`, `glm-ocr`, `paddleocr-vl-1.8` (Bildteil-Datei wurde in `mmproj-…`
umbenannt, sonst erkennt LM Studio sie nicht), `qwen/qwen3.5-9b`, `qwen4-35b-a3b`.
Zu Qwen4: Die Datei ist 2-Bit (IQ2_XXS), 25 GB, ohne `mmproj` (liest vermutlich keine Bilder). Rat war: nicht testen,
weil kleine Modelle schon 52/52 schaffen. Der Nutzer wollte nach den Tests entscheiden, ob er es auf 5 Seiten sehen will.
Die 16-GB-Grenze aus `LokaleKI/PROJEKTSTAND.md` gilt für Tests nicht (Aussage des Nutzers).

## Funde der Prüfung am Messskript (noch nicht behoben)
1. Weg B im Skript ist Granite-Docling (`lesen.py:44-58`), nicht wie vereinbart ein Bildmodell über LM Studio.
2. Ja/Nein-Lösungen werden falsch gezählt (`pruefen.py:52-60`): Antwort „Yes“ gegen die Lösung „True“ gilt als falsch,
   „not marked“ gegen „False“ sogar als erfunden.
3. Die Sekunden mischen Lesen und Extraktion (`messen.py:88-105`). Gespeicherte Zeiten für A ließen sich nicht wiederholen.
4. Die Liste „Zahlen von B, die in A fehlen“ wird nur gezählt (`messen.py:89`). Kurze Werte wie „Yes“ oder „5“ gelten immer
   als im Text gefunden. Der Vergleich Textschicht gegen Lesetext fehlt.
5. Ergebnisse je Feld werden nicht gespeichert. `mlx-vlm` fehlt in `requirements.txt`.
6. `values_match("12,5", "125")` ergibt True (`pruefen.py:58`). Für deutsche Beträge falsch.
7. Fehlerbehandlung: Fehler von `lms` werden verschluckt, ein Fehler bei LM Studio bricht den ganzen Lauf ab.
   Der Lese-Zwischenspeicher wird nie erneuert.
8. `backend/data/testsets/*/subset_*.json` sind weder ignoriert noch eingecheckt (die RealDoc-Fragen enthalten echte
   Namen). Der Nutzer hat die englischen Testsätze am 23.11. verworfen. Nicht mehr damit messen ohne Rückfrage.
9. README und `docs/` erwähnen die Messung nicht.

## Offene Fragen an den Nutzer
- Er wollte noch etwas zum **OCR-Layer (Textschicht in PDFs)** fragen. Daran erinnern.
- Bleiben die englischen Testsätze (und `subset_*.json`) im Projekt, oder gilt nur noch deutsches Material?
- Soll Weg B im Messskript durch LightOnOCR (über Docling) ersetzt werden?
