# Übergabe: M2, OCR-Modelle und Docling (Stand 2026-12-09, Nachtrag 2026-12-13 am Ende)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf Deutsch, kurz und in einfachen Worten. Lies zuerst `AGENTS.md`, dann
diese Datei. Vorgänger: `ki/uebergabe/UEBERGABE-M2-Leser-Vergleich.md` (Begriffe, ältere Messung, Funde am Messskript).

## Kurz
- In dieser Sitzung ging es **nur um OCR (Lesen)**, nicht um Gemma (Verstehen). Der Nutzer entscheidet erst nach der
  OCR-Wahl, ob Gemma überhaupt der richtige Weg ist. **Gemma nicht von sich aus laufen lassen.**
- Im Projekt und in Git hat sich nichts geändert: Alle Skripte und Ergebnisse liegen privat außerhalb des Projekts.
  Neu im Projekt ist nur diese Datei (und der Eintrag in `ki/README.md`). Commit und Push nur auf Anweisung.
- **Ergebnis:** LightOnOCR-3 0.8B ist der schnellste Leser bei vollem Ergebnis. Über die Docling-Vorlage liefert er ein
  `DoclingDocument` mit korrekten Tabellen. Granite-Docling V2 ist langsamer und hat eine Tabelle verschoben.

## Regeln des Nutzers aus dieser Sitzung
- **Parallel:** Auf seinem Mac nie Seite für Seite lesen. Seiten auf mehrere gleichzeitige Läufe verteilen
  (LM Studio `--parallel 4` plus gleichzeitige Anfragen, MLX `batch_generate`). Erst wenn alle Seiten fertig gelesen sind,
  kommt das Verstehen (Gemma) als eigener Schritt, und das nur auf Wunsch.
- **Zeiten melden:** Jede fertige Teilmessung sofort mit Geschwindigkeit melden (s je Seite, Gesamtzeit, wie viele parallel).
- **Vergleichsseite:** Neue Tests sollen ohne Handarbeit auf der Vergleichsseite erscheinen (siehe Skripte unten).
- **Für einfache Arbeit günstige Subagenten** (z. B. Haiku) nehmen, etwa zum Sichten von Testdaten.

## Ergebnis auf den 10 echten Seiten (nur OCR, 52 Soll-Werte)

| Leser | Lesen je Seite | Werte im Text | Docling-Dokument | Wie gemessen |
|---|---|---|---|---|
| LightOnOCR-3 0.8B, reiner Text | **9,7 s** | 52 | nein | LM Studio, 4 parallel |
| **LightOnOCR-3 0.8B über Docling** (`grounding`) | 14,6 s | 52 | **ja, Tabellen korrekt** | Docling-Vorlage + LM Studio, 4 parallel |
| LightOnOCR-2 1B | 12 s (einzeln 25 s) | 52 | nein | LM Studio, 4 parallel |
| LightOnOCR-3 1B | 17,2 s | 52 | nein | LM Studio, 4 parallel |
| Granite-Docling V2 2B | 19,9 s | 52 | ja, 1 Tabellenkopf um eine Spalte verschoben | MLX `batch_generate`, 10 auf einmal |
| LightOnOCR-3 4B | 28,6 s | 52 | nein | LM Studio, 4 parallel |
| PaddleOCR-VL 1.8 | 14 s | 52 | nein | einzeln (alt) |
| GLM-OCR | 14 s | 45 | nein | einzeln (alt) |

- **Nicht ganz fair:** Die alten Modelle (PaddleOCR, GLM, Qwen, Weg A) wurden einzeln gemessen, die neuen parallel. Parallel
  wären PaddleOCR und GLM wohl ebenfalls schneller. Offen: kurzer Nachlauf nur Lesen, parallel (je ca. 2 Minuten).
- „Werte im Text“ misst nur, ob der Soll-Wert irgendwo im gelesenen Text steht. Den Aufbau (Tabellen) sieht man in der
  Docling-Ansicht. Granite V2 mit Gemma: 50/52 Felder, beide Fehler kommen von der verschobenen Tabelle.
- Ein Gemma-Lauf für LightOnOCR-3 wurde auf Wunsch des Nutzers abgebrochen. Für die neuen Modelle gibt es keine Feldwerte.

## Recherche (Quellen siehe Sitzung, Stand Dezember 2026)
- **LightOnOCR-3** (08.10.2026, Apache 2.0): 0.8B und 4B auf Qwen3.5-Basis, die 1B mit dem Aufbau von LightOnOCR-2
  (direkter Ersatz). Hersteller empfiehlt die 4B, die 0.8B ist das „schnelle“ Modell. ParseBench 4B 75,1, 0.8B 74,6,
  1B 71,4, LightOnOCR-2 48,0. Prompt leer = Markdown, Prompt `grounding` = Blöcke mit Art und Box (0–1000).
  Es gibt keine offiziellen GGUF- oder MLX-Fassungen, nur welche aus der Community. Deutsch wird nicht ausdrücklich genannt.
- **Granite-Docling V2** (30.11.2026, Apache 2.0): 500M und 2B. Offizielle MLX-Fassung von IBM (8 Bit, Deutsch genannt).
  Ausgabe DocLang mit Boxen. Aufgaben-Prompts `<doclang> [<table>, <layout>]` usw.
- **PaddleOCR-VL 1.8** ist aktuell (03.12.2026). Das Lesemodell allein ist laut Hersteller für einzelne Bereiche gedacht,
  ganze Seiten brauchen die Layout-Stufe PP-DocLayoutV4. Prompts: `OCR:`, `Table Recognition:`, `Formula Recognition:`,
  `Chart Recognition:`, `Spotting:`, `Seal Recognition:`.
- **GLM-OCR:** kein neues Modell seit 02/2026. Gedacht ist es zweistufig mit PP-DocLayout-V3.
- **Qwen:** Ein kleines Qwen4 mit Bildeingang gibt es noch nicht (Qwen4-Max nur über API).

## Docling: was es macht und wie es eingebunden ist
- Reihenfolge: Foto, dann Leser, dann **Docling baut ein `DoclingDocument`**, daraus Chunks (`HybridChunker`) und Text für Gemma.
- Ein `DoclingDocument` hat je Block eine Art (Titel, Absatz, Tabelle, Kopf- und Fußzeile, Bild mit Kurzbeschreibung),
  eine Position (Seite und Rahmen) und echte Tabellen (Zellen mit Zeile, Spalte und Kopf-Kennung).
- **LightOnOCR-3 über Docling:** Vorlage `lightonocr3_08b` mit `ApiVlmEngineOptions(engine_type=API_LMSTUDIO,
  concurrency=4, params={model: "lightonocr-3-0.8b", max_tokens: 8000, temperature: 0.2, top_p: 0.9,
  reasoning_effort: "none"})`. Die 10 Bilder werden zu einer PDF zusammengefasst, damit die Seiten parallel laufen.
  Für die 1B gibt es keine Docling-Vorlage.
- **Stolperstellen (gelöst):**
  1. LightOnOCR-3 0.8B und 4B (Qwen3.5) schreiben in LM Studio sonst alles ins Denk-Feld, das Antwortfeld bleibt leer.
     Abhilfe: `reasoning_effort: "none"` (`chat_template_kwargs` hilft nicht).
  2. `Context size has been exceeded`: Beim Laden mit `--parallel 4` den Kontext auf `16384 * 4` setzen.
  3. Docling legt fett gesetzte Teile einer Zeile als Stücke ohne Position ab. `export_to_markdown(page_no=…)` verliert
     sie, darunter die Datumsangaben im Briefkopf. Abhilfe: ganzes Dokument mit `page_break_placeholder` exportieren
     und an den Trennern aufteilen. **Für die App beachten.**
  4. mlx-vlm 0.8.4: `batch_generate` nimmt kein `temperature`. MLX-Speicher wird erst mit Prozessende frei. Lesen und
     Gemma deshalb in getrennten Prozessen laufen lassen (sonst swappt der 32-GB-Mac), Gemma mit 16k Kontext.

## Heruntergeladene Modelle
- LM Studio: `lightonocr-3-0.8b` (mradermacher Q8_0 + mmproj f16), `lightonocr-3-1b` (richardyoung Q8_0 + mmproj),
  `lightonocr-3-4b` (mradermacher Q8_0 + mmproj f16). Die `mmproj`-Dateien wurden mit Präfix `mmproj-` umbenannt.
- Hugging-Face-Cache: `ibm-granite/granite-docling-v2-2b-mlx`.

## Dateien (privat, nicht ins Projekt oder nach Git, nicht veröffentlichen)
Ordner `/Users/abdullah/LokaleKI/ergebnisse/eigene/ocr_vergleich_2026-12-08/`:
- `vergleich.html`: Vergleichsseite (Übersicht OCR oben, je Seite Foto und Texte aller Leser in Tabs). Alte Fassung: `vergleich_alt.html`.
- `docling_ansicht.html`: zeigt, was Docling macht (Rahmen je Block auf dem Foto, Tabellen als Zeilen und Spalten),
  für LightOnOCR-3 0.8B und Granite V2.
- Skripte (Aufruf mit `PYTHONDONTWRITEBYTECODE=1 /Users/abdullah/PaperMind/backend/.venv/bin/python <skript>` aus dem Ordner):
  - `lauf_leser3.py [lesen|felder|beides] [Name …]`: LightOnOCR-3 über LM Studio, Standard nur Lesen.
  - `lauf_docling_lon3.py [0.8b|4b]`: LightOnOCR-3 über die Docling-Vorlage, Ergebnis in `lesen/docling_lightonocr-3-<größe>/dokument.json`.
  - `lauf_granite_v2.py [--felder]`: Granite V2 über MLX, Ergebnis in `lesen/granite_v2/`.
  - `bau_vergleich.py`: baut `vergleich.html` neu. Die Lauf-Skripte rufen es am Ende selbst auf. Ein neuer Leser
    erscheint, wenn sein Kürzel in `kuerzel.json` steht und es Texte `lesen/eigene/*.<Kürzel>.txt` gibt.
  - `zeige_docling.py <Ordner> [Ordner …]`: baut `docling_ansicht.html`.
- Kürzel der Lesetexte: LON3S (0.8B), LON3 (1B), LON3L (4B), LON3SD (0.8B über Docling), GD2 (Granite V2), dazu die alten.
- Zeiten: `zeiten_leser.json`, Felder: `felder_leser.json`.

## Testset-Auswahl (neu, noch nicht getestet)
`/Users/abdullah/LokaleKI/ergebnisse/testset_auswahl/` (von Haiku aus `backend/data/testsets/` gewählt, Begründungen in `AUSWAHL.md`):
7 RealDoc-PDFs (je 2 aus Finanzen, Medizin und Hypothek, 1 aus Logistik), 2 FATURA-Rechnungen und 4 Real5-Fotos
(2 schräg, 2 schlecht beleuchtet). Soll-Antworten: `realdoc/fragen.json`, FATURA-JSONs, `real5/loesungen.json`. Alles englisch.
Der Ordner liegt außerhalb des Projekts, weil `backend/data/testsets/` neue Unterordner nicht von Git ausschließt.

## Nächste Schritte (mit dem Nutzer abstimmen)
1. Der Nutzer sieht sich `docling_ansicht.html` an und sagt, ob ihm die Aufteilung durch LightOnOCR-3 über Docling passt.
2. Danach LightOnOCR-3 0.8B über Docling auf die Testset-Auswahl anwenden (parallel, nur OCR), Zeiten melden und die
   Ansicht dafür bauen. Erst auf seine Anweisung starten.
3. Offen und nur auf Wunsch: PaddleOCR und GLM parallel nachmessen (fairer Vergleich), die 4B über Docling, Gemma-Felder
   für LightOnOCR-3, Ausgabe von PaddleOCR in Tabellen umwandeln.
4. Weiter offen aus der Vorgänger-Übergabe: Frage des Nutzers zum **OCR-Layer (Textschicht in PDFs)** (in dieser Sitzung
   erinnert, aber noch nicht beantwortet), die Funde am Messskript, und ob Weg B im Messskript durch LightOnOCR über
   Docling ersetzt wird.

---

# Nachtrag 2026-12-13: Docling erklärt, blinde Flecken gefunden, Reparatur geplant (noch nicht gebaut)

## Was dem Nutzer erklärt wurde (für Rückfragen)
- **Docling ist keine Chunking-Strategie, sondern der Schritt davor.** Es macht aus der Ausgabe des Lesers ein
  `DoclingDocument`: Jeder Block hat eine Art (Überschrift, Absatz, Tabelle, Liste, Kopf- und Fußzeile), eine Position
  (Seite und Rahmen) und einen Platz im Aufbau (unter welcher Überschrift er steht).
- **Danach schneidet der `HybridChunker`** (Teil von docling-core) die Chunks, in zwei Stufen. Erst nach Aufbau: Er schneidet
  an Blockgrenzen, nie mitten durch Absätze oder Tabellen, und lässt Kopf- und Fußzeilen weg. Dann nach Länge: Er zählt
  Tokens mit dem Tokenizer des Embedding-Modells, teilt zu lange Blöcke und fasst kleine Blöcke unter derselben Überschrift
  zusammen. Jeder Chunk trägt die Überschriften-Kette (wird vor dem Embedding vorangestellt) sowie Seite und Rahmen seiner
  Blöcke. Damit kann die App später einen Treffer auf dem Foto markieren.
- Kette: Foto, dann Leser (LightOnOCR-3), dann Docling (`DoclingDocument`), dann `HybridChunker`, dann Embedding (BGE-M3),
  dann SQLite-Index. Parallel dazu: ganzer Text als Markdown an Gemma für die Felder.
- **Chunking, Embedding und Suche sind noch nirgends gebaut oder getestet.**

## Problem: blinde Flecken in der Docling-Ansicht
Der Nutzer hat in `docling_ansicht.html` (LightOnOCR-3 0.8B über Docling) Stellen ohne Rahmen gefunden: nummerierte Listen
(„1. Schriftlich …“, „2.1“ bis „2.4“), Aufzählungen und Teile fett gedruckter Zeilen.
- **Der Text fehlt nicht.** Er ist vollständig im `DoclingDocument`, nur ohne Position (`prov` leer), deshalb zeichnet die
  Ansicht keinen Rahmen. Auf den 10 Seiten betrifft das **39 von 211 Textelementen: 13 Listenpunkte und 26 Teilstücke
  fetter Zeilen**.
- **Ursache, vom Prüf-Agenten (Opus 5.5, high) im Docling-Code 2.157 belegt:** Docling vergibt jeden Blockrahmen absichtlich
  nur einmal (`docling/utils/chandra_utils.py:286-299`, `_Provenance.take`; Docstring um Zeile 843: abgeleitete Teile
  bleiben ohne Position). LightOnOCR nutzt diesen Baum-Bauer über `lightonocr_utils.py:220` (`_add_html_fragment`).
  - Fett gedruckte Teile: `_emit_runs` legt eine `inline`-Gruppe an, nur das erste Stück bekommt den Rahmen (`chandra_utils.py:484-512`).
  - Listen: Ein Listenblock ist kein `text_owner` (Zeile 562-575), `_list` legt jeden Punkt mit `prov=None` an (Zeile 680).
    Der Rahmen der Liste geht ganz verloren, weil Gruppen im `DoclingDocument` kein `prov` haben.
- **Folgen:** Für Chunks und Suche geht kein Text verloren. Aber (1) die App kann diese Stellen später nicht auf dem Foto
  markieren, und gerade Beträge, Daten und Fristen stehen in Bescheiden oft fett. (2) `export_to_markdown(page_no=…)`
  verliert diese Teile. Das wurde umgangen: In `lauf_docling_lon3.py` wird das ganze Dokument mit
  `page_break_placeholder` exportiert und aufgeteilt.
- **Davon getrennt:** Manche Rahmen setzt das Modell selbst ungenau. Beispiel: ein Tabellenrahmen, der zu weit rechts beginnt.
  Der Inhalt ist trotzdem vollständig (Tabelle 3 Spalten, erste Spalte voll). Das behebt keine der Lösungen.

## Lösungen, geprüft
- **Erste Idee (verworfen):** LightOnOCR-3 selbst aufrufen und das `DoclingDocument` Block für Block mit
  `parse_lightonocr_markdown` bauen. Der Prüf-Agent rät ab: Je Block entstünde eine eigene Seite, Bildunterschriften würden
  nicht mehr verknüpft, und die Angleichung der Überschriften-Ebenen über alle Seiten (`vlm_pipeline.py:397-404`) müsste
  man nachbauen. Die Parser-Schleife zu kopieren hieße rund 80 Zeilen, die bei jedem Update auseinanderlaufen.
- **Empfohlen (noch zu bauen):** eine kleine Hülle um `docling.utils.lightonocr_utils._add_html_fragment`, etwa 25 Zeilen,
  einmal beim Start gesetzt. Die Vorlage `lightonocr3_08b` bleibt unverändert. Die Hülle merkt sich `len(doc.texts)`, ruft
  das Original auf, liest `data-bbox` aus dem Fragment und gibt allen neuen Textelementen ohne `prov` diesen Rahmen
  (umgerechnet `x*Breite/1000`, `y*Höhe/1000`, Ursprung oben links). Das wirkt je Seite vor dem Zusammenfügen,
  Seitennummern setzt Docling danach selbst. Folge: Ein Listenpunkt wird mit dem Rahmen der ganzen Liste markiert,
  ein Teil einer fetten Zeile mit dem Rahmen seiner Zeile.
- **Beleg:** `test_box_huelle.py` (mit Beispieltext `test_box_beispiel.py`) im privaten Messordner, Aufruf wie die anderen
  Skripte. Ergebnis: ohne Hülle 20 von 26 Elementen ohne Rahmen, Liste und fetter Teil fehlen im Export je Seite. Mit Hülle
  0 von 26, beides ist drin. Doppelte Rahmen in einem Chunk sind harmlos (5 Rahmen, 1 verschieden). Beim Markieren
  doppelte einfach entfernen.
- **Risiko:** `_add_html_fragment` ist intern. Deshalb die Docling-Version festschreiben (2.157.0) und einen pytest dazu,
  der anschlägt, wenn ein Update das Verhalten ändert.
- Alternative (schwächer): Die Rohantwort des Modells bleibt in `conv_res.pages[i].predictions.vlm_response.text` erhalten.
  Eine Nachbearbeitung wäre möglich, aber Listen müsste man über ihre Reihenfolge zuordnen, das ist unsicherer.

## Was die nächste Sitzung tun soll (Plan, vom Nutzer noch nicht freigegeben)
1. Den Nutzer kurz fragen, ob die Hülle gebaut werden soll. Er hat den Plan gelesen, aber noch nicht zugestimmt.
2. Hülle in `lauf_docling_lon3.py` einbauen (vor `conv.convert`). Den Seiten-Export kann man dann wieder einfach machen,
   die Umgehung schadet aber auch nicht.
3. 10 Seiten neu lesen (`lauf_docling_lon3.py 0.8b`, ca. 2,5 Minuten, 4 parallel), Zeit melden, prüfen, dass kein
   Textelement mehr ohne `prov` ist, und `zeige_docling.py lesen/docling_lightonocr-3-0.8b lesen/granite_v2` neu bauen
   und öffnen. Der Nutzer schaut, ob die Lücken weg sind.
4. Danach nach Absprache: `HybridChunker` einmal auf das `DoclingDocument` anwenden und die Chunks zeigen (Text,
   Überschriften-Kette, Seite, Rahmen). Das wurde dem Nutzer angeboten, er hat noch nicht geantwortet.
5. Danach wie geplant: LightOnOCR-3 über Docling auf die Testset-Auswahl (`/Users/abdullah/LokaleKI/ergebnisse/testset_auswahl/`).
6. Wenn das später in die App geht: Hülle als eigenes Modul im Backend, Docling-Version in `requirements.txt` festschreiben, pytest.
