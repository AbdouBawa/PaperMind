# Ordner `ki/`: alles, was für KI-Sitzungen gedacht ist

Hier liegen Übergaben, Prompts und Pläne. Nicht in den Projektordner oder nach `docs/` (dort steht die Projektdoku).

| Ordner | Inhalt | Namensschema |
|---|---|---|
| `uebergabe/` | Stand für eine neue Sitzung (was ist fertig, was ist offen, Entscheidungen) | `UEBERGABE-<Thema>.md` |
| `prompts/` | Fertige Aufträge zum Kopieren in eine neue Sitzung | `PROMPT-<Thema>.md` |
| `plaene/` | Pläne für größere Vorhaben | `PLAN-<Thema>.md` |

## Aktuell
- `uebergabe/UEBERGABE-M3-Automatik.md`: **neuester Stand**, wird vom Skill `m3-weiterbauen` fortgeschrieben (Start: `prompts/PROMPT-M3-Automatik.md`)
- `prompts/PROMPT-M3-Start.md`: älterer Start (vor dem Umbau)
- `prompts/PROMPT-M2-Rueckblick.md`: was in der Sitzung „M2 abschließen“ gemacht wurde (für Arbeitsbericht oder Prüfung)
- `uebergabe/UEBERGABE-M2-Abschluss.md`: davor (M2 abgeschlossen: Fehlerlücken zu, Doku, HyDE- und Chat-Befund, nichts committet)
- `uebergabe/UEBERGABE-M2-Extraktion-Pruefen.md`: davor (KI-Extraktion mit Gemma 4, Fristen, Prüfen mit echten Daten)
- `prompts/PROMPT-M2-Abschluss.md`: Start der vorigen Sitzung
- `plaene/TESTS-SPAETER-M3.md`: Testideen für Meilenstein 3
- `uebergabe/UEBERGABE-M2-Chat-Suche-ViDoRe.md`: davor (Lesen am Upload, Chat, Suche in der App, ViDoRe-V3-Vergleich)
- `prompts/PROMPT-M2-Extraktion-Start.md`: älterer Start
- `plaene/PLAN-M2-Chat-Suche-Anbindung.md`: Plan dieser Sitzung
- `uebergabe/UEBERGABE-M2-Such-Auswertung-Reranker.md`: davor (blinde Such-Auswertung, Reranker gebaut und gemessen)
- `prompts/PROMPT-M2-Reranker-Weiter.md`: älterer Start
- `plaene/PLAN-M2-Such-Auswertung.md`: Plan der blinden Auswertung
- `uebergabe/UEBERGABE-M2-Suche-Backend.md`: davor (Suche im Backend gebaut)
- `prompts/PROMPT-M2-Suche-Weiter.md`: älterer Start
- `uebergabe/UEBERGABE-M2-OCR-Docling.md`: davor (OCR-Wahl, Docling, Nachtrag zu fehlenden Rahmen) (LightOnOCR-3 und Granite-Docling V2 gemessen, Docling eingebunden, Testset-Auswahl, Regeln des Nutzers; Nachtrag 13.12.: fehlende Rahmen und Reparaturplan)
- `uebergabe/UEBERGABE-M2-Leser-Vergleich.md`: Stand davor (Prüfung des Messskripts, erster Vergleich der Leser)
- `uebergabe/UEBERGABE-Meilenstein2.md`: Start von Meilenstein 2 (KI im Backend)
- `uebergabe/UEBERGABE-Refactoring.md`: ältere Übergabe (M1, Setup)
- `prompts/PROMPT-M2-Docling-Boxen.md`: älterer Start (fehlende Rahmen in Docling reparieren, jetzt in der neuen Übergabe enthalten)
- `prompts/PROMPT-M2-Pipeline.md`: Auftrag zum Bauen der Pipeline (Branch zuerst)
- `prompts/PROMPT-Pruefung-M2.md`: Auftrag zur unabhängigen Prüfung des Gebauten
- `plaene/PLAN-Redesign.md`: Redesign „Karteikarte“
- `plaene/PLAN-M2-Chunking-Suche.md`: Chunks, Embedding und Suche (Prototyp, Messung)
- `plaene/PLAN-M2-Backend-Suche.md`: Umsetzung der Suche im Backend (gebaut, committet in `124f358`)

Außerhalb: Testdaten in `backend/data/testsets/`, Messergebnisse in `backend/data/messung/`, Messzahlen gesammelt in `docs/messungen.md`,
private Daten der Such-Auswertung in `/Users/abdullah/LokaleKI/auswertung/`.
