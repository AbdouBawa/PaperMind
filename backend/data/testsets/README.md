# Testdaten für Meilenstein 2 (nur Englisch, Teilmengen)

Zum Testen der Pipeline (Lesen, Docling, Extraktion, Suche) bevor deutsche Dokumente dazukommen.
Die Rohdateien sind nicht eingecheckt (`.gitignore`), nur diese Beschreibung und die kleinen JSON-Listen.
Neu laden: siehe Abschnitt „Herkunft“. Auswahl zufällig mit Seed 42.

| Ordner | Inhalt | Menge | Lösungen |
|---|---|---|---|
| `realdoc-bench/` | Echte Dokumente aus Finanzen, Medizin, Hypotheken, Logistik (US-Formulare, Mehrseiter) | 37 PDFs, 100 Fragen | `subset_qa.json` (Frage, Soll-Antwort `gold_dict`), Herkunft und Rechte je Dokument in `subset_manifest.json` |
| `fatura/` | Synthetische Rechnungsbilder, 50 Layouts | 100 Bilder (2 je Layout) | `annotations/*.json` (Feld, Text, Position) |
| `real5-omnidocbench/` | Fotografierte Seiten (Schräge, Beleuchtung) aus Büchern, Aufsätzen, Zeitschriften | 20 Seiten je Ordner `Skew`, `Illumination` | `subset_loesungen_omnidocbench.json` (OmniDocBench-Format: Text, Tabellen, Layout) |

## Herkunft und Lizenz
- RealDoc-Bench: https://huggingface.co/datasets/Extend-AI/RealDoc-Bench. Fragen und Antworten CC BY 4.0.
  Die PDFs haben Rechte je Dokument, teils ungeklärt, 291 der 581 Dokumente sind von einer KI bearbeitet. Nur lokal nutzen,
  nicht weitergeben, bevor `subset_manifest.json` geprüft ist.
- FATURA: https://zenodo.org/records/10371464 (Zenodo nennt CC BY 4.0, eine Sammelseite nannte CC BY-NC-SA 4.0, vor Abgabe klären).
  Geladen aus `FATURA2.zip`, Bilder `images/` (weißer Hintergrund) und `Annotations/Original_Format`.
- Real5-OmniDocBench: https://huggingface.co/datasets/JiangWenxiang/Real5-OmniDocBench, Lösungen aus
  https://huggingface.co/datasets/opendatalab/OmniDocBench (`OmniDocBench.json`). Lizenz nicht geprüft.

## Grenzen
- Alles Englisch. Deutsche Prüfung bleibt bei den 4 Musterbescheiden und den eigenen Scans (privat, nicht hier).
- FATURA ist synthetisch. Real5 enthält keine Briefe oder Rechnungen und taugt nur für den Leseschritt.
- RealDoc-Fragen sind Feldfragen mit Soll-Antwort, keine freien Fragen.

## ViDoRe V3 HR (Suche, nicht eingecheckt)
`vidore-v3-hr/`: https://huggingface.co/datasets/vidore/vidore_v3_hr (CC BY 4.0, laut `documents_metadata`).
14 englische EU-Berichte, 1.110 Seiten mit Markdown, 1.908 Fragen (318 je Sprache, auch Deutsch), qrels mit Stufe 1/2.
Messung: `backend/tools/vidore/vidore_hr.py`, Ergebnis in `docs/messungen.md` (Abschnitt 5).
