# Ordner `ki/`: alles, was für KI-Sitzungen gedacht ist

Hier liegen Übergaben, Prompts und Pläne. Nicht in den Projektordner oder nach `docs/` (dort steht die Projektdoku).

| Ordner | Inhalt | Namensschema |
|---|---|---|
| `uebergabe/` | Stand für eine neue Sitzung (was ist fertig, was ist offen, Entscheidungen) | `UEBERGABE-<Thema>.md` |
| `prompts/` | Fertige Aufträge zum Kopieren in eine neue Sitzung | `PROMPT-<Thema>.md` |
| `plaene/` | Pläne für größere Vorhaben | `PLAN-<Thema>.md` |

## Aktuell
- `uebergabe/UEBERGABE-M2-OCR-Docling.md`: **neuester Stand** (LightOnOCR-3 und Granite-Docling V2 gemessen, Docling eingebunden, Testset-Auswahl, Regeln des Nutzers; Nachtrag 13.12.: fehlende Rahmen und Reparaturplan)
- `uebergabe/UEBERGABE-M2-Leser-Vergleich.md`: Stand davor (Prüfung des Messskripts, erster Vergleich der Leser)
- `uebergabe/UEBERGABE-Meilenstein2.md`: Start von Meilenstein 2 (KI im Backend)
- `uebergabe/UEBERGABE-Refactoring.md`: ältere Übergabe (M1, Setup)
- `prompts/PROMPT-M2-Docling-Boxen.md`: **Start der nächsten Sitzung** (fehlende Rahmen in Docling reparieren)
- `prompts/PROMPT-M2-Pipeline.md`: Auftrag zum Bauen der Pipeline (Branch zuerst)
- `prompts/PROMPT-Pruefung-M2.md`: Auftrag zur unabhängigen Prüfung des Gebauten
- `plaene/PLAN-Redesign.md`: Redesign „Karteikarte“
- `plaene/PLAN-M2-Chunking-Suche.md`: Chunks, Embedding und Suche (noch nicht freigegeben)

Außerhalb: Testdaten in `backend/data/testsets/`, Messergebnisse in `backend/data/messung/`.
