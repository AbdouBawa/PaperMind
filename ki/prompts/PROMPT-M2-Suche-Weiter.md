# Prompt: M2 Suche, weiterarbeiten (zum Einfügen in einen neuen Chat)

Lies `AGENTS.md` und danach `ki/uebergabe/UEBERGABE-M2-Suche-Backend.md` ganz (bei Bedarf auch den Nachtrag am Ende von
`ki/uebergabe/UEBERGABE-M2-OCR-Docling.md`). Antworte auf Deutsch, kurz, in einfachen Worten. Ich habe wenig Token-Budget.

**Lage:** Auf dem Branch `m2-chunking-suche` ist die Suche im Backend gebaut (Chunking, BGE-M3, Vektor- plus Stichwortsuche,
`GET /api/search`, 96 Tests grün), aber **nicht committet**. Das Lesen (OCR) hängt noch nicht am Upload, es wird nichts automatisch
indexiert. Auf zwei fremden Verträgen (Fitnessvertrag, Arbeitsvertrag als Handyfotos) war die Suche schwach (Hit@1 2/9 und 5/9),
und die Fehler liegen an der Suche, nicht am Lesen. Zwei Ursachen: (1) Alltagssprache findet die Stelle nicht, hier würde ein Reranker helfen;
(2) 11 von 116 Chunks haben keine Seite und keinen Rahmen, weil Docling Rahmen nur einmal vergibt. Deshalb ist die geplante Hülle
um `_add_html_fragment` jetzt begründet. Außerdem lief die Jobcenter-Messung (22 von 26) mit einem Messfehler (`doc.filter` verliert Textstücke
ohne Position) und gehört neu gemessen.

**Zuerst:**
1. Prüfe mit `git status` und `backend/.venv/bin/pytest backend/tests -q`, dass die Übergabe zum Ist-Stand passt.
2. Frag mich kurz, ob du den Stand auf `m2-chunking-suche` committen sollst (nicht ohne meine Antwort).
3. Frag mich, womit ich weitermachen will. Deine Empfehlung: **erst die Rahmen-Reparatur** (Hülle um `_add_html_fragment`, siehe Übergabe, mit pytest und
   festgeschriebener Docling-Version), dann die zwei Verträge und die Jobcenter-Briefe **neu lesen und neu messen**, danach den **Reranker** `bge-reranker-v2-m3` testen.
   Das Anhängen des Lesens an den Upload ist eine größere Arbeit und wird vorher geplant.

**So arbeiten:** Plan nennen, vom Advisor (Tool `advisor`, Fable 5.2) beurteilen lassen, dann bauen, Ergebnis wieder vom Advisor prüfen lassen.
Zeiten sofort melden, Seiten parallel lesen, kein Gemma ohne meine Anweisung, Subagenten sparsam und günstig. Private Dateien (Verträge, Fragen,
Lese-Ergebnisse) liegen unter `/Users/abdullah/LokaleKI/` und bleiben außerhalb des Projekts. Zugangsdaten in `backend/.env` nie lesen.
Commit und Push nur auf meine Anweisung.
