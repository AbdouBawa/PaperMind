# Plan: Blinde Auswertung der Suche (M2, Stand 2026-12-13)

Ziel: Die Suche ohne Verzerrung messen. Eine KI, die nichts über unsere Kette weiß, schreibt Fragen nur aus den
Seitenbildern. Unsere Suche beantwortet sie, ein anderes Modell beurteilt, ob die Treffer die Antwort enthalten.

## Misstände der bisherigen Messung und was der neue Test dagegen tut
| Misstand | Gegenmittel |
|---|---|
| Jobcenter-Fragen von Claude nach Lesen des OCR-Textes (kennt Wortlaut) | Schreiber sieht nur die Seitenbilder (PNG), nie OCR-Text, Chunks, Code oder diesen Plan. Fester Prompt im Projekt. |
| `doc.filter` verliert Textstücke | Jedes Dokument wird einzeln gelesen und ganz indexiert (wie ein Upload), nie geteilt. |
| Treffer zählt nur mit Seite, 11 Chunks ohne Seite | Treffer = Richter sagt „enthält die Antwort“. Seite nur als Zusatzangabe. |
| Anker-Vergleich als Zeichenkette scheitert an OCR-Fehlern | Richter (frischer Claude-Sonnet-Subagent, Wahl des Nutzers) entscheidet je Frage und Chunk ja/nein. Gegenproben: Negativprobe aus fremdem Dokument, wörtliche Belege, Stichprobe für den Nutzer. |
| ß-Fehler in `build_match_query` (`casefold` macht ß zu ss) | Vorher beheben (`lower`), pytest. |
| 9 Fragen je Dokument | Etwa 15 je Dokument, 5 Dokumente (dok1 bis dok5), Arten getrennt ausgewertet. |
| Fragen nach den Ergebnissen anpassen | Fragen werden vor dem ersten Lauf eingefroren (SHA-256 im Lauf festgehalten), nie nachträglich geändert. |
| Lese- und Suchfehler vermischt | Je verfehlter Frage: steht der Beleg überhaupt im gelesenen Text (unscharfer Vergleich)? Sonst „Lesefehler“. |

## Fragen-Schreiber
- Claude Sonnet als frischer Subagent je Dokument, bekommt nur die Pfade der Seitenbilder und den Prompt
  `backend/tools/suche/prompts/fragen_schreiben.md`.
- Je Dokument etwa 15 Fragen: `wortnah` (Fakt mit Wörtern der Seite), `alltag` (eigene Worte, wie ein Laie fragt),
  `zahl_datum`, `tabelle` (falls vorhanden), 3 bis 4 `ohne_antwort` (passt zum Dokument, steht aber nicht drin).
- Felder je Frage: `id`, `art`, `frage`, `antwort` (kurz), `seite`, `beleg` (wörtlich vom Bild abgeschrieben).
- Schreiber und Richter sind beide Sonnet, aber getrennte Sitzungen. Der Richter sieht weder Rang noch Suchart.
- Jede Frage wird global und nur im eigenen Dokument gesucht (ähnliche Dokumente verfälschen sonst).

## Ablauf (ein Werkzeug, Schritte einzeln oder `alles`)
`backend/.venv/bin/python -m backend.tools.suche.auswertung <schritt>`
1. `vorbereiten`: Original kopieren, Seiten als PNG rendern (1600 px Höhe). Schreiber und Leser sehen dieselben Bilder.
2. `lesen`: LightOnOCR-3 0.8B über Docling, 4 Seiten parallel, Zeiten je Seite. (Code aus `lauf_dok.py` ins Projekt geholt.)
3. Fragen schreiben lassen (Subagent), dann `fragen-pruefen`: Schema, Seiten gültig, einfrieren.
4. `suchen`: alle Dokumente in einen gemeinsamen Index (temporäre DB im Lauf-Ordner, danach gelöscht), jede Frage in drei Arten:
   gemischt (Backend-`SearchService`), nur Vektor, nur Stichwort. Top 10 speichern.
5. `bewerten`: Richter je (Frage, Chunk) für die Top 5, Zwischenspeicher nach Text-Hash, damit gleiche Paare nur einmal laufen.
6. `bericht`: `bericht.md` mit Hit@1, Recall@3, Recall@5, MRR, Dokument@1 je Dokument, Art und Suchart; Scores der Fragen ohne Antwort
   gegen die mit Antwort; Lese- gegen Suchfehler; Zeiten; Übereinstimmung Richter und Zeichenkette.

## Ordnerstruktur
Im Projekt (Code, eingecheckt):
```
backend/tools/README.md          Übersicht aller Messwerkzeuge
backend/tools/messen/            Lesen: Weg A gegen B (bleibt)
backend/tools/suche/prototyp.py  alter Prototyp (bleibt)
backend/tools/suche/auswertung.py, lesen.py, richter.py, kennzahlen.py, prompts/
backend/tests/test_auswertung.py Kennzahlen und Fragen-Prüfung
```
`indexieren.py` ist durch `auswertung.py` ersetzt und gelöscht (liegt noch in Commit `124f358`).

Ergebnis siehe `backend/tools/suche/README.md`. Privat, außerhalb des Projekts (ein Ort, ersetzt die verstreuten Ordner, alte bleiben unangetastet als Kopie-Quelle):
```
/Users/abdullah/LokaleKI/auswertung/
  README.md
  dokumente/<dok>/original.*, seiten/seite_NN.png, info.json
  lesen/<dok>/<leser>/dokument.json, lesen.json
  fragen/<dok>/<autor>__<datum>.json
  laeufe/<JJJJ-MM-TT_HHMM>/konfig.json, treffer.json, urteile.json, bericht.md
```

## Nicht in diesem Schritt
Rahmen-Reparatur, Reranker (kommt später als vierte Suchart), Gemma, Commit.
