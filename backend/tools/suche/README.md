# Blinde Auswertung der Suche

Ziel: messen, wie gut die Suche des Backends Antworten in eigenen Dokumenten findet, ohne dass das Ergebnis
durch die Art der Fragen geschönt wird.

## Wer macht was
| Rolle | Wer | Sieht |
|---|---|---|
| Fragen-Schreiber | frischer Claude-Subagent je Dokument, Prompt `prompts/fragen_schreiben.md` | nur die Seitenbilder, nie den gelesenen Text, Chunks oder Ergebnisse |
| Leser | LightOnOCR-3 0.8B über Docling (`ocr_lesen.py`), 4 Seiten parallel | dieselben Seitenbilder |
| Suche | `SearchService` des Backends, dazu nur Vektor und nur Stichwort | gelesenen Text |
| Richter | frischer Claude-Subagent, Prompt `prompts/richter.md` | je Paar nur Frage, Soll-Antwort und einen Abschnitt, gemischt und ohne Rang |

Fragen werden vor dem ersten Lauf eingefroren: Der Lauf hält ihren SHA-256 fest. Nach einem Lauf nicht mehr ändern,
sondern einen neuen Katalog mit neuem Datum anlegen (alte nach `fragen/_alt/`).

## Was gemessen wird
- Jede Frage in 6 Sucharten: gemischt, nur Vektor, nur Stichwort, je **global** (alle Dokumente in einem Index)
  und **nur im eigenen Dokument** (zeigt, ob Fehler nur von ähnlichen anderen Dokumenten kommen).
- Treffer = der Richter sagt, der Abschnitt belegt die Soll-Antwort. Beurteilt werden die Top 5.
  Kennzahlen: Hit@1, Recall@3, Recall@5, MRR@5, Dokument@1.
- Richter-Gegenprobe: je Frage ein Abschnitt aus einem fremden Dokument (Falsch-Ja-Quote), Abschnitte mit
  wörtlichem Beleg (sollten „enthält“ bekommen), `stichprobe.md` mit 20 Urteilen zum Selbstprüfen.
- Verfehlte Fragen: steht der Beleg im gelesenen Text (Suchfehler) oder nicht (Lese- oder Abschreibfehler)?
- Fragen ohne Antwort: Score des besten Treffers gegen Fragen mit Antwort.

## Reranker vergleichen
`suchen --reranker <HF-ID>` (mehrfach möglich) fügt je Modell eine Suchart hinzu. Der Bericht vergleicht je Frage mit „gemischt“
(besser / schlechter / gleich) und zeigt, ob der Reranker-Score Fragen ohne Antwort abtrennt.
Urteile werden in `urteile_zwischenspeicher.json` (Wurzel) gespeichert: Gleiche Frage, Soll-Antwort und Abschnitt werden nie zweimal gerichtet.
`richter <lauf>` nennt vorher, wie viele Paare neu sind.

## Ordner (privat)
```
/Users/abdullah/LokaleKI/auswertung/
  dokumente/<dok>/original/, seiten/seite_NN.png, seiten.pdf, info.json
  lesen/<dok>/<leser>/dokument.json, lesen.json
  fragen/<dok>/<autor>__<datum>.json
  laeufe/<JJJJ-MM-TT_HHMM>/konfig.json, treffer.json, paare.json, auftrag_<dok>.json, urteile_<dok>.json, bericht.md, stichprobe.md
```
Der Such-Index eines Laufs wird nach dem Suchen gelöscht.

## Ablauf
Siehe Kopf von `auswertung.py`: `vorbereiten` → `lesen` → Fragen schreiben lassen → `pruefen` → `suchen`
→ `richter` (Aufträge schreiben, je Dokument ein Richter-Subagent) → `bericht`.

## Grenzen
- Schreiber und Richter sind beide Claude (Sonnet). Der Richter sieht aber nie, welche Suche welchen Abschnitt fand.
- Wenige Dokumente (5) und rund 55 Fragen mit Antwort: Unterschiede von 1 bis 2 Fragen sind Zufall.
- Der Richter beurteilt nur die Top 5. Ein Treffer auf Rang 6 bis 10 zählt als verfehlt.
