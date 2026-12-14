# Übergabe: M2 abgeschlossen, Fehlerlücken zu, Doku nachgezogen (Stand 2026-12-14, Branch `m2-chunking-suche`)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf **Deutsch, kurz, einfach**. Lies zuerst `AGENTS.md`, dann diese Datei.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-Extraktion-Pruefen.md` (Extraktion, Fristen, Prüfen: Einzelheiten dort).

## Stand
- **Nichts aus dieser und der vorigen Sitzung ist committet.** Letzte Commits: `0f5b08a`, `f1cc132`. Commit nur auf Anweisung.
- Der Nutzer hat für die Abnahme M2 eine ZIP auf dem Schreibtisch (`PaperMind-M2.zip`, Stand 14.12. 00:37). Sie enthält
  **nicht** die Änderungen danach (Fehlerlücken, Doku, Typ-Auswahl war schon drin). Ohne `ki/`, `CLAUDE.md`, `.claude/`.
- Tests: **148 Backend, 58 Frontend**, typecheck und build grün.

## In dieser Sitzung gebaut
- **Vorschau** (Prüfen und Detail) immer als `iframe`: Paperless liefert für Bilder ein Archiv-PDF, `<img>` zeigte nichts.
- **Auswertestand am Upload:** `extract_status`/`extract_error`/`extract_seconds` in `UploadOut`. Die Warteschlange setzt
  „laeuft“ vor „gelesen“. Jede Ausnahme in `ExtractionService.run` setzt „fehler“, `ReadingQueue.start()` markiert beim
  Neustart laufende Auswertungen als unterbrochen.
- **Oberfläche:** Upload-Zeile mit dritter Zeile (wird ausgewertet / ausgewertet / nicht ausgewertet), Prüfen-Seite mit
  Hinweis und Nachladen, Position über die ID statt den Index, Typfeld als Auswahl (`TypeSelect`), „Im Chat befragen“ als
  Link, veraltete „Meilenstein 2“-Texte ersetzt.
- **Fehlerlücken** (`backend/tests/test_fehlerfaelle.py`):
  - Von Paperless abgelehnter Import wird nicht gelesen bzw. nachträglich entfernt (`UploadRepository.discard_derived`),
    `POST /read` gesperrt.
  - Reranker ohne Netz → Suche ohne Reranker, Fehlschlag gemerkt. BGE-M3 ohne Netz → 503 `model_unavailable`.
  - `stop()` mit Stopp-Signal und `join(10 s)`.
  - Deutsche Meldungen für 404/405, JSON für unerwartete 500.
  - Frontend: Grenzen fürs Nachfragen (`lib/polling.ts`).
- **`CHAT_TOP_K`** (Standard 5). 10 halfen in der Stichprobe nicht.
- **Doku:** README, `docs/api.md`, `architektur.md`, `messungen.md` (Abschnitte 6, 6a, 7, 7a), `tests.md`, `design.md`,
  `entscheidungen.md` (18 bis 24).
- Testdaten anonymisiert: `test_extraction.py` nutzt „Jobcenter Musterstadt“ und 1.234,56 EUR; Doku sagt „Behördenbriefe“.

## Befunde
- **HyDE-Probe:** Frage und Hypothese zusammen als Suchtext → die richtige Stelle fiel bei allen drei Fragen aus den Top 20.
  Die übliche Variante (Hypothese nur für Vektoren) ist **nicht gemessen**. Nicht eingebaut, Messung in M3 (ViDoRe).
- **Chat-Schwäche:** Die Vertragsfrage des Nutzers scheitert, weil die Antwort in einer OCR-Tabelle steht und andere
  AGB-Stellen ablenken. Mit nur der richtigen Stelle antwortet Gemma richtig. Eine Idee für M3: Tabellen beim Chunken als
  „Beschriftung: Wert“ ausgeben oder den Chat auf ein Dokument begrenzen.

## Offen (für M3 oder auf Wunsch)
- Kein Knopf „Auswertung wiederholen“. Prüfen speichert nicht. Kein Rückschreiben nach Paperless, keine Feiertage.
- Prüfen-Seite und Upload-Zeile bei 375 px nicht angesehen.
- Upload 6 ist gelesen, aber nie ausgewertet (der Nutzer wollte keine weiteren Auswertungen).
- Testideen: `ki/plaene/TESTS-SPAETER-M3.md`.

## Regeln des Nutzers (unverändert)
- `backend/.env` nie lesen. Private Daten nur unter `backend/data/privat/` oder außerhalb des Projekts, Inhalte eigener
  Dokumente nicht in Antworten wiederholen.
- Oberfläche auf :5174 (5173 gehört einer anderen App). Nur eigene Prozesse beenden.
- Plan → Advisor → bauen → Advisor. Zeiten sofort melden. Vor Richter-Läufen Paare und Tokens nennen. Kein FATURA mehr.

## Nachtrag nach der Durchsicht (Agent `reviewer`)
- Behoben: Fristen mit Bezug „vor Vertragsende“/„zum Quartalsende“ bleiben ohne Datum; Auswertung verwirft ihr Ergebnis,
  wenn Paperless währenddessen ablehnt; `/review` überspringt abgelehnte Uploads; Prüfen behält Liste und Entscheidungen,
  wenn nur ein Neuladen scheitert; Typfeld wird Freitext, solange die Typliste nicht geladen ist.
- Nur dokumentiert (README „Bekannte Einschränkungen“): „sicher“ bei sehr kurzen Werten/Jahreszahlen, kein Sperren bei
  gleichzeitigem Auswerten, alte Auswertung bleibt beim Nachlesen stehen, Token-Grenze 1.500 bei vielen Beträgen.
- **Für den Nutzer zu entscheiden:** `CLAUDE.md` beschreibt „Prüfen“ noch als „Heute noch mit erfundenen Beispieldaten“.
  Nicht geändert, weil es die Anweisungsdatei des Nutzers ist.
