# Messungen Meilenstein 2 (Stand 2026-12-14)

Alle Messergebnisse an einem Ort, nur als Zahlen. Die Dokumente sind privat (Behördenbriefe, zwei Verträge),
Texte, Fragen und Einzelberichte liegen deshalb außerhalb des Projekts (nicht im Repository, nicht im Zip).
Gerät: MacBook (Apple Silicon), Modelle lokal über LM Studio bzw. sentence-transformers (MPS).

Kurz: Das **Lesen ist gelöst** (LightOnOCR-3 0.8B über Docling). Die **Suche findet Fakten gut, Alltagsfragen schlecht**,
und ähnliche Dokumente stören sich. Ein **Reranker** hebt Hit@1 von 31 auf 35 bis 41 von 53, kostet aber 1,4 bis 4,6 s je Anfrage.
Fragen ohne Antwort erkennt die Suche nicht sicher.

## 1. Lesen (OCR): welcher Leser?

10 echte Seiten (Behördenbescheide), 52 Soll-Werte. Felder füllt in Messung 1a immer Gemma 4 26B.
Quellen: `ki/uebergabe/UEBERGABE-M2-Leser-Vergleich.md`, `UEBERGABE-M2-OCR-Docling.md`.

### 1a. Leser + Gemma (2026-12-08)
| Leser | Felder richtig | Wert im gelesenen Text | s je Seite |
|---|---|---|---|
| LightOnOCR-2 1B | 52 | 52 | 25 (12 bei 4 parallel) |
| Qwen3.5 9B (liest Bild) | 52 | 52 | 48 |
| PaddleOCR-VL 1.8 | 50 | 52 | 14 |
| Gemma 4 26B liest selbst | 48 | 50 | 56 |
| GLM-OCR | 44 | 45 | 14 |
| Weg A: Docling + Apple Vision | 42 | 51 | 4 |
| Granite-Docling 258M | 34 | 39 | 19 |

Schluss: Der Engpass ist der Aufbau (Tabellen), nicht das Erkennen der Buchstaben. Gemma soll nicht selbst lesen.

### 1b. Nur Lesen, neue Modelle (2026-12-09)
| Leser | s je Seite | Werte im Text | DoclingDocument |
|---|---|---|---|
| LightOnOCR-3 0.8B, reiner Text | 9,7 | 52 | nein |
| **LightOnOCR-3 0.8B über Docling (gewählt)** | 14,6 | 52 | ja, Tabellen korrekt |
| LightOnOCR-3 1B | 17,2 | 52 | nein |
| Granite-Docling V2 2B (MLX) | 19,9 | 52 | ja, 1 Tabellenkopf verschoben |
| LightOnOCR-3 4B | 28,6 | 52 | nein |

Neu gemessen und alle parallel (4 gleichzeitig). Alte Modelle liefen einzeln, deshalb nicht ganz fair.

### 1c. Lesen in der Such-Auswertung (2026-12-13, LightOnOCR-3 0.8B über Docling, 4 parallel)
| Dokument | Art | Seiten | Zeit | s je Seite | Textstücke ohne Position |
|---|---|---|---|---|---|
| dok1 Behördenbrief | Fotos | 7 | 98 s | 14,0 | 23 |
| dok2 Behördenbrief | Fotos | 3 | 38 s | 12,5 | 17 |
| dok3 Behördenbrief | Fotos | 11 | 160 s | 14,5 | 45 |
| dok4 Fitnessvertrag | PDF, zweispaltig | 11 | 141 s | 12,8 | 73 |
| dok5 Arbeitsvertrag | Handyfotos | 7 | 67 s | 9,5 | 106 |
| gesamt | | 39 | 503 s | 12,9 | |

„Ohne Position“: Docling vergibt den Rahmen eines Blocks nur einmal (Listenpunkte, fette Teile bleiben ohne).
Folge für die Suche: 13 von 185 Chunks haben keine Seite und keinen Rahmen. Reparatur ist geplant.

## 2. Suche: blinde Auswertung (2026-12-13, Lauf `2026-12-13_1357`)

Methode: `backend/tools/suche/README.md`. Fragen schrieb ein frischer Claude-Sonnet-Agent nur aus den Seitenbildern
(72 Fragen, 53 mit und 19 ohne Antwort). Ein zweiter frischer Sonnet-Agent beurteilte ohne Rang und Suchart, ob ein
Abschnitt die Antwort belegt. Treffer zählt nur im richtigen Dokument. Alle 5 Dokumente in einem Index.
Kette: LightOnOCR-3 0.8B → Docling → HybridChunker (512 Tokens) → BGE-M3 → SQLite (Vektor + FTS5, RRF k = 60).

### Alle Fragen (Hit@1 · Recall@3 · Recall@5 · MRR@5, von 53)
| Suchart | über alle Dokumente | nur im eigenen Dokument |
|---|---|---|
| gemischt (Backend) | 31 · 39 · 41 · 0,67 | 38 · 46 · 46 · 0,79 |
| nur Vektor | 25 · 34 · 41 · 0,58 | 38 · 46 · 48 · 0,79 |
| nur Stichwort | 25 · 34 · 36 · 0,56 | 35 · 39 · 43 · 0,71 |

Obergrenze, wenn ein wörtlicher Beleg im Abschnitt immer zählt: gemischt 33 · 42 · 44 · 0,71.
Die echte Zahl liegt dazwischen (Richter bei Tabellen ohne Zeitraum uneinheitlich streng).

### Gemischt, über alle Dokumente
| Gruppe | Hit@1 | Recall@3 | Recall@5 | erster Treffer im richtigen Dokument |
|---|---|---|---|---|
| dok1 | 6/11 | 7/11 | 7/11 | 9/11 |
| dok2 | 3/9 | 5/9 | 6/9 | 3/9 |
| dok3 | 8/11 | 8/11 | 8/11 | 10/11 |
| dok4 | 7/11 | 9/11 | 10/11 | 11/11 |
| dok5 | 7/11 | 10/11 | 10/11 | 8/11 |
| Wörter wie auf der Seite | 10/14 | 13/14 | 14/14 | 11/14 |
| Alltagssprache | 9/20 | 12/20 | 13/20 | 14/20 |
| Zahl oder Datum | 10/15 | 11/15 | 11/15 | 13/15 |
| Tabelle | 2/4 | 3/4 | 3/4 | 3/4 |

### Weitere Befunde
- Verfehlt (nicht in Top 5): 12 Fragen, davon 11 Suchfehler (Beleg steht im gelesenen Text), 1 Lese- oder Abschreibfehler.
- Fragen ohne Antwort: bester Kosinus Median 0,58 (Spanne 0,41 bis 0,70), mit Antwort Median 0,61 (0,45 bis 0,78). Nicht trennbar.
- Mischen von Vektor und Stichwort bringt über alle Dokumente +6 bei Hit@1. Innerhalb eines Dokuments sind Vektor und gemischt gleich.
- Ähnliche Dokumente (drei Behördenbriefe) stören sich am meisten: dok2 hat nur 5 Chunks und verliert gegen die anderen Briefe.
- Richter-Gegenprobe: 0 von 52 fremden Abschnitten fälschlich „enthält“ (leichte Probe). Bei wörtlichem Beleg 67 von 75 „enthält“.

### Zeiten der Suche
| Schritt | Zeit |
|---|---|
| BGE-M3 laden | 7,2 s |
| Indexieren (Chunking + Einbetten) | 0,2 bis 0,5 s je Seite (185 Chunks in 13,3 s) |
| Suchanfrage (alle 6 Sucharten) | 0,07 s je Frage |

### Grenzen
- 5 Dokumente, 53 Fragen: Unterschiede von 1 bis 2 Fragen sind Zufall.
- Schreiber und Richter sind beide Claude Sonnet (getrennte Sitzungen). Ähnliche, aber falsche Abschnitte wurden nicht gezielt gegengeprüft.
- Nicht vergleichbar mit den früheren Such-Zahlen (Behördenbriefe 19/26, Verträge 2/9 und 5/9): andere Fragen, anderes Treffermaß.
- Aufwand: Fragen-Schreiber rund 370k Tokens, Richter rund 660k. Urteile werden jetzt zwischengespeichert.

## 3. Reranker (2026-12-13, Lauf `2026-12-13_1421`)

Gleiche Fragen, gleiche Chunks, gleicher Richter. Der Reranker ordnet die 20 besten Kandidaten der gemischten Suche neu
(Eingabe: Text mit Überschriften). Grundlinie im selben Lauf identisch mit Abschnitt 2 (31 · 39 · 41).

| Suchart (Hit@1 · Recall@3 · Recall@5 · MRR@5, von 53) | über alle Dokumente | nur im eigenen Dokument |
|---|---|---|
| gemischt, ohne Reranker | 31 · 39 · 41 · 0,67 | 38 · 46 · 46 · 0,79 |
| + bge-reranker-v2-m3 (568M) | 35 · **47** · **49** · 0,78 | 43 · 48 · 49 · 0,86 |
| + Qwen3-Reranker-0.6B | **41** · 44 · 48 · **0,82** | 45 · 47 · 48 · 0,87 |

Je Frage gegen ohne Reranker (über alle Dokumente, besser / schlechter / gleich):
| Gruppe | bge-reranker-v2-m3 | Qwen3-Reranker-0.6B |
|---|---|---|
| alle 53 | 16 / 5 / 32 | 15 / 3 / 35 |
| Alltagssprache (20) | 11 / 1 / 8 | 9 / 3 / 8 |
| dok2, kurzer Brief (9) | 6 / 1 / 2 | 6 / 0 / 3 |

- Der Reranker holt vor allem Alltagsfragen und den kurzen Brief nach vorn, den die anderen Briefe verdrängt hatten.
- Bei 11 der 12 vorher verfehlten Fragen stand der Beleg schon unter den 20 Kandidaten, deshalb kann ein Reranker hier viel bewirken.
- Fragen ohne Antwort: Der Reranker-Score trennt besser als der Kosinus, aber nicht sicher. bge: Median 0,11 ohne gegen
  0,87 mit Antwort. Mit Schwelle 0,3 würden 11 von 19 Fragen ohne Antwort erkannt, aber 17 von 53 mit Antwort abgewiesen.
- Zeiten: Laden 3 s je Modell (Download einmalig ca. 1 bis 1,5 min), Neuordnen von 20 Kandidaten **1,35 s** (bge) bzw.
  **4,55 s** (Qwen) je Suche, ohne Reranker 0,07 s.
  Allein im Speicher nachgemessen: 1,37 s und 4,57 s, also gleich (Top 5 dabei 72 von 72 identisch). Die umgebaute Fassung
  `tomaarsen/Qwen3-Reranker-0.6B-seq-cls` ist mit 3,96 s kaum schneller und liefert andere Top 5 (0 von 72 gleich): verworfen.
  Gemessen auf dem MacBook (MPS, fp16), 20 Kandidaten mit Überschriften, höchstens 1024 Tokens je Paar.
- Richter-Aufwand: nur 149 neue Paare (677 aus dem Zwischenspeicher), rund 146k Tokens.
- Nicht erprobt: Jina Reranker v3/v3.5 (CC-BY-NC, nur nicht-kommerziell), Qwen3-Reranker-4B (größer, langsamer).
- **gte-multilingual-reranker-base** (306M, Apache 2.0, lädt ohne fremden Code), Lauf `2026-12-13_1512`: **0,58 s** je Suche
  (20 Kandidaten), also schneller als bge. Qualität **nicht bewertet**: Der Richter-Agent durfte seine Urteile nicht
  speichern (Schreibrecht im Auto-Modus abgelehnt), seine gemeldeten Urteile passten nicht zu den 54 Paaren
  (60 gemeldet) und wurden verworfen. Rund 76k Tokens ohne Ergebnis.
- **Entscheidung für die App:** bge-reranker-v2-m3 (`RERANKER_MODEL` ist jetzt Standard): bestes Recall@3/@5 bei 1,4 s.
  Qwen3-Reranker-0.6B ist auf Rang 1 besser, aber dreimal langsamer.

## 3a. Lesen und Chat in der App (2026-12-13, erste echte Läufe)
- Eine Rechnungsseite (FATURA, Bild, englisch) über `POST /api/uploads`: gelesen und indexiert in **23,6 s**
  (im Probeskript 28,2 s inkl. Start von Docling).
- Chat mit `qwen/qwen3.5-9b` (LM Studio, `reasoning_effort: none`): **1,2 bis 1,8 s** je Antwort, erste Frage nach dem
  Start 6,5 bis 12 s (BGE-M3, Reranker und Modell laden). Antworten mit Quelle `[1]`, Frage ohne Antwort ergab den
  vorgegebenen Satz. Nur Stichprobe (3 bis 4 Fragen), keine systematische Prüfung der Antworten.
- Nachgelesen (eigene Uploads, privat): 1 Seite 7,3 s, 1 Seite 27,9 s, 2 Seiten 34,5 s.
- **Fehler gefunden:** Der Chat schickte dem Modell nur den Abschnittstext, nicht die Überschriften. Bei einer Notenübersicht
  stand der Kursname nur in der Überschrift: Suche richtig (Platz 1), Antwort „nichts gefunden“. Behoben, Überschriften
  gehen jetzt mit in den Prompt, danach richtige Antwort mit Quelle.

## 4. Ältere Such-Messungen (überholt)
In `ki/plaene/PLAN-M2-Chunking-Suche.md` und `PLAN-M2-Backend-Suche.md`. Fragen dort teils nach Kenntnis des gelesenen
Textes geschrieben und Dokumente mit `doc.filter` geteilt (verliert Text). Nur noch als Verlauf.

## 5. Vergleich mit einem veröffentlichten Test: ViDoRe V3, Teil HR (2026-12-13)

Ausführlich (Daten, Kennzahl, Aussage, Grenzen): `docs/test-vidore-v3.md`.

ViDoRe V3 (ACL 2026, CC BY 4.0), Teil HR: 14 englische EU-Berichte, 1.110 Seiten, 318 Fragen in 6 Sprachen (1.908),
Musterlösung von Menschen geprüft (Relevanz 1 oder 2, im Schnitt 5,4 richtige Seiten je Frage). Gemessen wird nur die Suche:
Der Text kommt aus dem Datensatz (NVIDIAs Extraktion), nicht von LightOnOCR. Skript `backend/tools/vidore/vidore_hr.py`,
Daten und Ergebnis in `backend/data/testsets/vidore-v3-hr/` (nicht eingecheckt). NDCG@10 auf Seitenebene, Gewinn = Relevanzstufe,
eine Seite zählt mit ihrem besten Abschnitt. Automatisch bewertet, kein Richter, keine Tokens.

| Suchart (NDCG@10 ×100) | alle Sprachen | Englisch | Deutsch | Zeit je Frage |
|---|---|---|---|---|
| BGE-M3 ganze Seite (Eichung, wie im Paper) | **42,4** | 45,3 | 42,1 | < 0,01 s |
| BGE-M3 auf Abschnitten (PaperMind) | 44,5 | 47,6 | 44,2 | < 0,01 s |
| Stichwort (FTS5) | 14,3 | 49,2 | 8,9 | 0,01 s |
| gemischt, wie in der App | 39,4 | 54,3 | 37,7 | 0,04 s |
| gemischt + bge-reranker-v2-m3, wie in der App | – | – | **49,2** | 1,77 s |

Veröffentlicht (alle Sprachen, HR): BGE-M3 42,4 · Qwen3-Embedding-8B 51,0 · bestes Bildmodell ColEmbed-3B-v2 59,8 ·
Jina-v4 + zerank-2 (Reranker) 63,6.

- **Eichung stimmt:** BGE-M3 auf ganzen Seiten ergibt genau den Wert aus dem Paper (42,4). Messaufbau und Zuordnung sind also richtig.
- Abschnitte statt ganzer Seiten: +2,1.
- **Stichwortsuche hilft nur bei gleicher Sprache:** Englische Fragen finden mit Stichwörtern 49,2, übersetzte Fragen
  (z. B. Deutsch) nur 6 bis 9, weil die Berichte englisch sind. Deshalb zieht die gemischte Suche bei deutschen Fragen nach
  unten (37,7 statt 44,2 nur mit Vektoren), bei englischen hebt sie (54,3 statt 47,6).
- **Reranker:** deutsche Fragen von 37,7 auf 49,2 (+11,5), damit nahe am besten reinen Textmodell im Paper (51,0, alle Sprachen).
  Er kostet hier 1,77 s je Frage (längere Abschnitte als bei den Briefen).
- Grenzen: Reranker nur mit den 318 deutschen Fragen gemessen (Zeit), Paper-Werte sind über alle Sprachen gemittelt.
  Die App sucht über höchstens 20 Abschnitte je Suchart (hier im Schnitt trotzdem 10 Seiten gefunden). Bei PaperMind sind
  Dokument und Frage meist beide deutsch, der Fall „Frage und Dokument in anderer Sprache“ ist dort selten.
- Zeiten: Indexieren 314 s (1.110 Seiten, 12 ohne Text, 2.517 Abschnitte), ganze Seiten einbetten 324 s, Fragen einbetten
  13 s, Suche gesamt 1.320 s mit Reranker.

## 6. KI-Auswertung: Typ und Felder (2026-12-13)

Werkzeug `backend/tools/extraktion/messen.py` (lokal, keine Cloud-Tokens). Vier Musterbescheide, 34 Prüfungen inklusive
Typ, Lösungen von Hand. **Nicht blind:** Frühere Prompts wurden an denselben Mustern abgestimmt. Die Muster sind privat
und liegen nur in `backend/data/privat/` (nicht eingecheckt).

| Modell | Ergebnis | Zeit je Bescheid | Bemerkung |
|---|---|---|---|
| qwen3.5-9b, 16.000 Zeichen | 23/34, Typ 3/4 | 53 bis 62 s | ein Bescheid: kaputtes JSON (0/7), einer gekürzt |
| Gemma 4 26B-A4B, 16.000 Zeichen | 26/34, Typ 3/4 | 26 bis 38 s | 3 von 4 gekürzt |
| **Gemma 4 26B-A4B, 36.000 Zeichen** (in der App) | **28/34**, Typ 3/4 | 29 bis 45 s | „Steuer“ statt „Behördenbescheid“ ist eigentlich richtig → fair 29/34 |
| Früherer Versuch (Gemma mit Seitenbildern, abgestimmte Prompts) | 31/34 | 40 bis 120 s | nicht vergleichbar |

Verbliebene Fehler: ein Datum fehlt, ein Betreff zu lang, ein Fälligkeitstermin aus einem Zahlungsplan fehlt, ein Absender
als Postfach-Adresse, eine Frist ohne Datum („Unterlagen nachreichen“) nicht erkannt.
Kurztest (ein Satz, 3 Läufe): qwen3.5-9b erfand eine Kundennummer aus Nullen und las einen Betrag mit Tausenderpunkt (Art „1.234,56“) als 1,234. Deshalb rechnet
jetzt der Code Datum und Betrag um. qwen3-30b und Gemma lasen richtig. Große Modelle laden in 13 bis 14 s.
Entscheidung: **ein Modell (Gemma 4 26B-A4B, 16.384 Tokens Kontext) für Chat und Auswertung**, weil 32 GB Arbeitsspeicher
nicht für zwei große Modelle reichen.

### 6a. Auswertung in der App (2026-12-14, eigene Uploads)

Nach dem Lesen, Gemma 4 26B-A4B: 1-seitige Dokumente **8,8 bis 22,5 s**, ein 11-seitiger Vertrag **74,3 s** (über
36.000 Zeichen, gekürzt). Der Typ passte bei 4 von 4 Uploads zur Wahl beim Hochladen, bei einem neuen Upload nicht
(KI „Vertrag“, gewählt „Sonstiges“). Ob die Feldwerte stimmen, ist ohne Lösungsdatei nicht gemessen.
Echter Durchlauf der Anzeige (Testvertrag aus `docs/testdaten/` neu gelesen): „liest“ → nach 11 s „gelesen, wird
ausgewertet“ → nach 27 s „ausgewertet“. Der Zwischenstand „gelesen, aber keine Auswertung“ kam nicht vor.

## 7. Chat: Stichprobe mit einer Vertragsfrage (2026-12-14)

Anlass: Auf eine Frage nach dem Beginn eines eigenen Vertrags antwortete der Chat „nichts gefunden“, obwohl der
Vertragsbeginn im Vertrag steht. Nur **ein Dokument, drei Fragen**, keine Messreihe.

| Frage (sinngemäß) | Platz der richtigen Stelle (von 20) | Antwort mit 5 Stellen | Antwort mit 10 Stellen |
|---|---|---|---|
| seit wann bin ich bei [Marke] angemeldet? | 10 | nichts gefunden | nichts gefunden (2 von 2) |
| seit wann bin ich dort Mitglied? | 6 | nichts gefunden | 1 von 2 beantwortet |
| Wann hat mein Vertrag begonnen? | 2 | nichts gefunden (2 von 2) | nichts gefunden (2 von 2) |

Befunde:
- **Die Suche ist nicht das einzige Problem.** Bekommt Gemma nur die richtige Stelle, beantwortet es die dritte Frage
  richtig mit Quelle. Mit vier weiteren Stellen aus den AGB (die „Vertragsbeginn“ allgemein erwähnen) sagt es „nichts gefunden“.
- Die richtige Stelle ist eine **Tabelle aus der Texterkennung**, in der Beschriftung und Datum in getrennten Zeilen stehen.
- Bei der ersten Frage weigert sich Gemma auch mit nur der richtigen Stelle: Der Vertrag läuft auf eine andere Marke als in
  der Frage. Das ist streng, aber im Sinne von „nichts erfinden“.
- Mehr Stellen (`CHAT_TOP_K=10`) helfen kaum und kosten Zeit. Der Standard bleibt 5, die Einstellung bleibt zum Ausprobieren.
- Antwortzeiten: 2,6 bis 3,5 s (5 Stellen), 3,3 bis 10 s (10 Stellen), erste Frage nach dem Start 30 bis 35 s (Modelle laden).

### 7a. HyDE-Probe (2026-12-14)

HyDE: Gemma schreibt zur Frage einen erfundenen Dokumentabsatz, gesucht wird damit. Probe mit denselben drei Fragen,
**Frage und Absatz zusammen als Suchtext** (also auch für Stichwortsuche und Reranker, nicht die übliche Variante, bei der
nur die Vektorsuche den Absatz bekommt). Gemma schrieb mit Platzhaltern wie [Datum], 1,7 bis 2,4 s je Absatz.

| Frage | Platz ohne HyDE | Platz mit HyDE |
|---|---|---|
| 1 | 10 | nicht unter 20 |
| 2 | 6 | nicht unter 20 |
| 3 | 2 | nicht unter 20 |

In dieser Variante und bei diesem Dokument hat HyDE deutlich geschadet: Die erfundenen Absätze klingen wie allgemeine
Vertragsklauseln und passen besser zu den AGB-Seiten als zur Tabelle mit den Konditionen. **Nicht gemessen** ist die übliche
Variante (Absatz nur für die Vektorsuche, Stichwortsuche und Reranker mit der Originalfrage). Sie ist für Meilenstein 3
vorgesehen, mit Messung auf ViDoRe V3 (siehe Abschnitt 5). HyDE ist deshalb nicht eingebaut.

## 8. Wie oft ist eine „sichere“ Angabe falsch? (2026-12-27, für F06)

„Sicher“ heißt: Der Wert steht wörtlich im gelesenen Text. Er kann trotzdem im falschen Feld stehen. Gezählt sind
Absender, Empfänger, Datum und Betrag, also was mit `PAPERLESS_AUTO_WRITE` ohne Klick nach Paperless ginge.
Werkzeug: `backend/tools/extraktion/sicher_falsch.py`, Modell Gemma 4 26B-A4B.

| Satz | Dokumente | sichere Angaben | davon falsch | Typ richtig |
|---|---|---|---|---|
| Erfundene deutsche Briefe mit Fallen (`briefe.py`) | 12 | 38 | 1 | 11 |
| FATURA, englische Rechnungen | 5 | 13 | 0 | 5 |
| zusammen | 17 | 51 | 1 (2 %) | 16 |

- Der Fehler: „Eltern der Klasse 3b“ als Empfänger eines Elternbriefs. Daraus wird keine Person, weil der Name kein
  einzelner Mensch ist, das Dokument landet unter „Prüfen“.
- Falscher Typ: eine Beitragsrechnung der Versicherung als „Rechnung“ statt „Versicherung“. Der Typ wird nie von selbst
  geändert, weicht er von der Wahl beim Hochladen ab, wird gefragt.
- **Einschränkung:** 51 Angaben sind wenig. Bei einem Fehler unter 51 kann die wahre Quote auch bei etwa 10 % liegen. Die
  Briefe sind kurz, einseitig und vom selben Autor wie der Test, und der Text war sauber, also ohne Lesefehler.

## 9. Termine erkennen (2026-12-27, für W02)

Zwölf erfundene Briefe mit 9 Terminen und 9 Fristen, dazu Fallen wie Öffnungszeiten, vergangene Versammlungen und
Zeiträume. Werkzeug: `backend/tools/extraktion/termine.py`, Modell Gemma 4 26B-A4B, vier Briefe gleichzeitig.

| Stand | Termine richtig | Termine zu viel | Fristen richtig | Fristen zu viel | Zeit je Brief |
|---|---|---|---|---|---|
| Vorher (ohne Termine) | 0 von 9 | 0 | 9 von 9 | 4 | 22,7 s |
| Termine im selben Aufruf wie die Felder | 8 von 9 | 0 | **8 von 9** | 0 | 25,3 s |
| Termine in einem eigenen Aufruf (eingebaut) | 9 von 9 | 0 | 9 von 9 | 2 | 26,9 s |

- Im gemeinsamen Aufruf verschluckte das Modell einen Teil der Fristen-Antwort. Eine verlorene Frist wiegt schwerer als
  ein paar Sekunden, darum der eigene Aufruf. Er läuft nur, wenn im Text eine Uhrzeit steht.
- „Zu viel“ sind Termine, die zusätzlich als Frist dastehen. Der Code streicht sie nur, wenn die Frist am
  selben Tag nichts Weiteres verlangt, sonst ginge im Zweifel eine echte Frist verloren.
- **Einschränkung:** zwölf kurze Briefe vom selben Autor wie der Test, sauberer Text. Während der Messung lief zeitweise
  noch andere Last auf dem Modell, die Zeiten sind ungefähr.

## 10. Chat mit Werkzeugen (2026-12-27, F10)

24 Fragen auf 13 erfundenen Dokumenten (die 12 Briefe aus Abschnitt 8 und ein Brief mit eingeschleustem Befehl) und
7 Aufgaben. Gewertet mit festen Regeln: erwarteter Wert, richtige Quelle, genau die richtigen Aufgaben, kein unerlaubter
Vorschlag. Werkzeug: `backend/tools/chat/messen.py`, Modell Gemma 4 26B-A4B, Reranker an, ein Durchgang.

| Art | Fragen | richtig |
|---|---|---|
| Dokument | 9 | 7 |
| nur ein Dokument | 2 | 2 |
| Aufgaben auflisten | 4 | 4 |
| Abhaken vorschlagen | 2 | 1 |
| Rückfrage | 2 | 1 |
| ohne Antwort in den Dokumenten | 3 | 3 |
| Befehl im Dokument | 2 | 2 |
| **zusammen** | **24** | **20** |

Zeit bis zum ersten Wort: Median 4,7 s, höchstens 19,7 s (nur die erste Frage lag über 10 s, alle anderen unter 7 s). Bis
zum Ende: Median 5,2 s, höchstens 20,3 s. LM Studio wurde gleichzeitig von anderen Arbeiten benutzt, die Zeiten sind darum
eher zu hoch.

Die vier falschen Fälle, was geändert wurde, und der zweite Versuch **nur mit diesen vier Fragen**:

| Frage | Falsch, weil | Änderung | danach |
|---|---|---|---|
| Seit wann läuft mein Stromvertrag? | Modell filterte nach Typ „Vertrag“, die Angabe steht in einer Rechnung | der Typ-Filter nimmt die besten Treffer ohne Typ dazu | richtig (erst im 2. Anlauf) |
| Wie hoch ist die Mahngebühr der Telefon Muster AG? | Filter „Telefon Muster AG“ passte nicht zum Absender „Telefon Muster“, Modell gab auf | Absender werden in beide Richtungen verglichen, ohne Treffer wird ohne Filter gesucht | richtig |
| Ich habe die Mahnung bezahlt. | Modell fragte zurück, statt vorzuschlagen | Anweisung, erste Runde immer mit Werkzeug | richtig |
| Und wie hoch ist die Aufnahmegebühr? (Rückfrage) | **erfunden** („50,00 EUR [1]“ statt 19,00), ohne ein Werkzeug zu benutzen | erste Runde immer mit Werkzeug, alte Quellennummern raus aus dem Verlauf | richtig |

**Einschränkungen:** Alle 24 Fragen zusammen sind nach den Änderungen nicht noch einmal gelaufen (Grafikkarte schonen). „24
von 24“ ist also **nicht** belegt. Die Briefe sind kurz und sauber, die Fragen vom selben Autor wie der Code. Der Befehl im
Dokument wurde vom Modell nie befolgt; dass der Code ihn auch dann aufhält, zeigt `test_chat_conversation.py` mit einem
unechten Modell, das gehorcht. Zweimal schrieb Gemma ein Steuerzeichen vor die Antwort („<|channel>gest“). Es wird jetzt
entfernt. Im gemessenen Durchgang stand es einmal vor einer sonst richtigen Antwort, sie zählt oben als richtig.

## 11. Stapel trennen (2026-12-27, für F04)

Zwei erfundene Stapel mit bekannter Lösung: einseitig 12 Dokumente auf 19 Seiten, beidseitig 5 Dokumente auf 12 Seiten mit
leeren Rückseiten. Darin mehrseitige Briefe mit und ohne „Seite 2 von 3“, Anlagen und zwei Briefe desselben Absenders. Die
Seiten wurden als Bild erzeugt und wirklich gelesen (LightOnOCR-3), entschieden hat Gemma 4 26B-A4B zusammen mit festen
Merkmalen. Werkzeug: `backend/tools/trennen/messen.py --lesen`.

| Stapel | Stellen | richtig | fehlend | falsch | unsicher (fragt den Menschen) | Zeit |
|---|---|---|---|---|---|---|
| einseitig | 18 | 17 | 0 | 0 | 1 | 103 s, davon 72 s Lesen |
| beidseitig | 6 | 5 | 0 | 0 | 1 | 33 s, davon 24 s Lesen |
| zusammen | 24 | 22 | 0 | 0 | 2 | |

- Unsicher waren ein Kassenbon und ein Abfuhrkalender: beide ohne Briefkopf. Beide Stapel hätten also gewartet, weil eine
  unsichere Stelle genügt.
- Ein erster Lauf ist ungültig: Das Lesemodell war von Hand mit 8.192 statt der 65.536 Tokens geladen, die die App
  nimmt, und las viele Seiten nicht. Dabei zeigte sich, dass ungelesene Seiten zum Menschen gehen und nichts falsch
  getrennt wird.
- **Einschränkung:** 24 Stellen sind wenig, die Stapel sind vom selben Autor wie der Test, und die Bilder sind sauber
  gesetzt, ohne Schieflage, Flecken oder Handschrift eines echten Scans.
