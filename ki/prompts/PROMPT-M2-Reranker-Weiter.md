Lies AGENTS.md und danach ki/uebergabe/UEBERGABE-M2-Such-Auswertung-Reranker.md vollständig. Alle Messzahlen stehen in docs/messungen.md.

Ausgangslage:
- Branch m2-chunking-suche. Blinde Such-Auswertung (backend/tools/suche/) und Reranker im Backend (standardmäßig aus) sind gebaut und committet.
- Gemessen: ohne Reranker Hit@1 31/53, mit bge-reranker-v2-m3 35/53 (1,37 s je Suche), mit Qwen3-Reranker-0.6B 41/53 (4,57 s).
- Urteile des Richters werden zwischengespeichert, ein neuer Lauf richtet nur neue Paare.

Vorgehen:
1. Prüfe mit git status und backend/.venv/bin/pytest backend/tests -q, ob die Übergabe zum Ist-Stand passt.
2. Frag mich, womit du beginnen sollst. Vorschlag aus der Übergabe: weitere Reranker testen (gte-multilingual-reranker-base,
   Qwen3-Reranker-4B, zerank-2), oder kleine Chunks zusammenlegen, oder Tempo für viele Dokumente, oder Lesen an den Upload hängen.

Arbeitsweise:
- Erst Plan, vom Advisor (Fable 5.2) beurteilen lassen, dann bauen, das Ergebnis wieder vom Advisor prüfen lassen.
- Antworte auf Deutsch, kurz, in einfachen Worten. Mein Token-Budget ist knapp: vor jedem Richter-Lauf die Zahl der neuen Paare und die geschätzten Tokens nennen.
- Zeiten sofort melden, Seiten parallel lesen, kein Gemma ohne meine Anweisung.
- Private Dateien liegen unter /Users/abdullah/LokaleKI/ und bleiben außerhalb des Projekts. backend/.env nie lesen.
- Commit und Push nur auf meine Anweisung.
