# Test der Suche mit ViDoRe V3 (Teil HR)

Stand 2026-12-13. Kurzfassung der Zahlen auch in `docs/messungen.md`, Abschnitt 5.

## Worum es geht

Die Suche von PaperMind soll mit einem **öffentlichen, veröffentlichten Test** verglichen werden, nicht nur mit eigenen
Fragen. Gewählt wurde **ViDoRe V3** (ACL 2026, „ViDoRe V3: A Comprehensive Evaluation of Retrieval Augmented Generation
in Complex Real-World Scenarios“, Rangliste im MTEB-Leaderboard). Der Test prüft, ob eine Suche zu einer Frage die
richtigen **Seiten** eines Dokumentbestands findet.

## Die Daten

| | |
|---|---|
| Quelle | https://huggingface.co/datasets/vidore/vidore_v3_hr, Lizenz CC BY 4.0 |
| Teil | HR (Personal und Arbeitsmarkt), einer von 10 Teilen |
| Dokumente | 14 Berichte der EU, alle **englisch** |
| Seiten | 1.110 (12 davon ohne Text) |
| Fragen | 318, jeweils in 6 Sprachen (Englisch, Deutsch, Französisch, Italienisch, Portugiesisch, Spanisch), zusammen 1.908 |
| Musterlösung | von Menschen geprüft: zu jeder Frage die passenden Seiten mit Stufe 1 (relevant) oder 2 (sehr relevant), im Schnitt 5,4 Seiten je Frage |
| Text der Seiten | im Datensatz mitgeliefert (Markdown aus NVIDIAs Extraktion) |
| Ablage | `backend/data/testsets/vidore-v3-hr/` (nicht eingecheckt, etwa 900 MB mit PDFs) |

## Was gemessen wurde

1. Der mitgelieferte Text jeder Seite wird in ein `DoclingDocument` umgewandelt und läuft durch **dasselbe Chunking und
   dieselbe Suche wie in der App** (BGE-M3, Stichwortsuche FTS5, Mischung RRF, Reranker bge-reranker-v2-m3).
   Jede Seite ist dabei ein eigenes „Dokument“. Ergebnis: 2.517 Abschnitte, kein Text ging verloren.
2. Jede Frage wird mit fünf Sucharten gestellt (Tabelle unten).
3. Die Abschnitte werden zu Seiten zusammengefasst: Eine Seite zählt mit ihrem besten Abschnitt.
4. Bewertung **automatisch** mit der Musterlösung, kein KI-Richter, keine Tokens.

**Kennzahl NDCG@10** (0 bis 100, höher ist besser): Wie weit oben die richtigen Seiten unter den ersten 10 Treffern
stehen. Eine sehr relevante Seite zählt doppelt, ein Treffer auf Platz 1 zählt mehr als auf Platz 10. 100 hieße: alle
richtigen Seiten ganz oben. Gleiche Rechnung wie im Paper (Gewinn = Relevanzstufe, wie `pytrec_eval` in MTEB).

**Nicht gemessen:** das eigene Lesen (LightOnOCR). Der Text kommt aus dem Datensatz. Ein Lauf mit eigenem Lesen
würde etwa 4 Stunden dauern (1.110 Seiten × 13 s).

## Ergebnisse

| Suchart (NDCG@10) | alle Sprachen | Englisch | Deutsch | Zeit je Frage |
|---|---|---|---|---|
| BGE-M3 auf ganzer Seite (**Eichung**, Aufbau wie im Paper) | **42,4** | 45,3 | 42,1 | unter 0,01 s |
| BGE-M3 auf Abschnitten (Vektorsuche von PaperMind) | 44,5 | 47,6 | 44,2 | unter 0,01 s |
| Stichwortsuche (FTS5) | 14,3 | 49,2 | 8,9 | 0,01 s |
| gemischt, wie in der App | 39,4 | 54,3 | 37,7 | 0,04 s |
| gemischt + Reranker, wie in der App | nicht gemessen | nicht gemessen | **49,2** | 1,77 s |

Weitere Sprachen (alle Sprachen gemischt ohne Reranker): Französisch 37,7, Italienisch 35,7, Portugiesisch 35,9, Spanisch 35,2.

Veröffentlichte Werte im Paper (HR, über alle Sprachen gemittelt):

| Verfahren | NDCG@10 |
|---|---|
| BGE-M3 (Text) | 42,4 |
| Qwen3-Embedding-8B (bestes reines Textmodell) | 51,0 |
| ColEmbed-3B-v2 (bestes Bildmodell) | 59,8 |
| Jina-v4 (Text) + Reranker zerank-2 | 63,6 |

## Was das aussagt

1. **Der Messaufbau stimmt.** BGE-M3 auf ganzen Seiten ergibt genau den Wert aus dem Paper (42,4). Zuordnung der Seiten,
   Musterlösung und Rechnung sind also richtig, die übrigen Zahlen sind vergleichbar.
2. **Abschnitte sind etwas besser als ganze Seiten** (44,5 gegen 42,4). Das Chunking von PaperMind schadet nicht, es hilft leicht.
3. **Die Stichwortsuche hilft nur, wenn Frage und Dokument dieselbe Sprache haben.** Englische Fragen auf englische
   Berichte: 49,2. Übersetzte Fragen: 6 bis 9, weil die Wörter nicht vorkommen. Darum hebt die gemischte Suche
   englische Fragen (54,3 statt 47,6) und drückt deutsche (37,7 statt 44,2).
4. **Der Reranker ist der größte Hebel:** deutsche Fragen von 37,7 auf 49,2 (+11,5). Das Paper nennt für einen Reranker
   +13,2. Mit Reranker liegt PaperMind bei deutschen Fragen nahe am besten reinen Textmodell des Papers (51,0).
5. **Abstand zur Spitze:** Bildmodelle und stärkere Reranker erreichen 60 bis 64. Dafür bräuchte es größere Modelle
   und mehr Rechenzeit je Suche.

## Grenzen (ehrlich)

- Der Reranker lief nur mit den 318 deutschen Fragen (Zeit). Die Werte des Papers sind über 6 Sprachen gemittelt.
  Ein fairer Vergleich bräuchte alle 1.908 Fragen (etwa 45 bis 60 Minuten).
- Fragen und Dokumente sind hier oft in **verschiedenen Sprachen**. In PaperMind sind beide meist deutsch, dort hilft die
  Stichwortsuche (siehe eigene Messung in `docs/messungen.md`, Abschnitte 2 und 3).
- Die App betrachtet je Suchart nur die besten 20 Abschnitte. Auch so kamen im Schnitt 10 Seiten zusammen.
- Englische EU-Berichte sind etwas anderes als deutsche Briefe und Verträge. Der Test zeigt die Güte der Suche allgemein,
  nicht für jeden Dokumenttyp.

## Zeiten (MacBook, Apple Silicon, MPS)

| Schritt | Zeit |
|---|---|
| Download (4 Dateien, 442 MB) | 27 s (lag schon vor) |
| Umwandeln, Chunking, Einbetten von 1.110 Seiten | 314 s |
| Ganze Seiten einbetten (Eichung) | 324 s |
| 1.908 Fragen einbetten | 13 s |
| Alle Suchen inklusive Reranker (318 Fragen × 1,77 s) | etwa 10 min |
| Gesamt | 1.320 s (22 min) |

## Nachmachen

```bash
PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m backend.tools.vidore.vidore_hr
```
Das Skript liest die Parquet-Dateien in `backend/data/testsets/vidore-v3-hr/`, legt dort `index.db` und
`seiten_vektoren.npy` an (beim nächsten Lauf wiederverwendet) und schreibt `ergebnis.json`. `--ohne-reranker` spart die
10 Minuten. Für einen neuen Index `index.db` löschen.

## Nebenbei gefunden

Ein Dokument ganz ohne Text (leere Seite) ließ das Speichern der Abschnitte abstürzen (`ChunkRepository.replace_for_upload`
mit leerer Liste). Das hätte auch die App getroffen, etwa bei einem leeren Scan. Behoben, mit Test.
