# Übergabe: M2, KI-Extraktion (Typ und Felder), Fristen, Prüfen mit echten Daten (Stand 2026-12-13, Branch `m2-chunking-suche`)

Für eine neue KI-Sitzung. Antworte dem Nutzer auf **Deutsch, kurz, einfach**. Lies zuerst `AGENTS.md`, dann diese Datei.
Vorgänger: `ki/uebergabe/UEBERGABE-M2-Chat-Suche-ViDoRe.md`.

## Ziel des Nutzers
Meilenstein 2 **schnell abnahmefähig** machen. Keine langen Testreihen mehr, Tests kommen in M3
(Ideen gesammelt in `ki/plaene/TESTS-SPAETER-M3.md`). **FATURA nicht mehr verwenden** (für den Nutzer ohne Sinn).
Das Übungsblatt gibt für M2 keine feste Liste vor (wird im Abnahmegespräch festgelegt). Stichpunkte im Blatt:
KI-Modelle eingebunden, Schnittstellen, Fehlerbehandlung für KI-Aufrufe, Validierung der KI-Ausgaben, KI in der Oberfläche,
Edge Cases. Dem Professor als „kommt in M3“ nennen: Rückschreiben nach Paperless, Kalender (.ics), Chat mit Werkzeugen,
Verlauf/Rückgängig, Zusammenfassung in der Detailansicht, ausführliche Tests.

## Committet (auf Anweisung des Nutzers, nicht gepusht)
- `f1cc132` Backend: Lesen am Upload, Chat, Reranker als Standard, ViDoRe-V3-Messung (Stand der Vorgänger-Sitzung)
- `0f5b08a` Frontend: Chat-Seite mit Umschalter, Lesestand in der Upload-Zeile

## Gebaut in dieser Sitzung, NICHT committet
**Backend**
- `services/extraction.py`: zwei Aufrufe an LM Studio mit JSON-Schema (`response_format json_schema`):
  1. Typ (Enum der 12 Typen aus `document_types.py`, Eingabe erste 4.000 Zeichen),
  2. Felder: Grundfelder (titel, absender, empfaenger, dokumentdatum, betreff, aktenzeichen_oder_kundennummer,
     gesamtbetrag, zusammenfassung, betraege[], fristen[]) plus Feldgruppe je Typfamilie (rechnung / bescheid / vertrag).
  - Eingabe: gelesener Text aus der Tabelle `chunks` (in Lesereihenfolge, mit Seitenmarken), kein Dateiname. Höchstens
    `EXTRACTION_MAX_CHARS` = 36.000 Zeichen, sonst gekürzt und `truncated` vermerkt.
  - Datum und Betrag rechnet der **Code** um (`parse_date`, `parse_amount`), nicht das Modell.
  - `konfidenz` ist eine **feste Regel**, keine Wahrscheinlichkeit: Wert im gelesenen Text belegt → 0,95 („sicher“),
    nicht belegt → 0,5, vom Modell formuliert (Titel, Zusammenfassung) → 0,7, leer → 0. `quelle` = „Seite n“.
  - Fehler: `ExtractionUnavailableError` (503, LM Studio aus), `ExtractionInvalidError` (502, kaputtes JSON, unbekannter Typ),
    `ExtractionNotReadyError` (409, Upload nie gelesen). Ungültige Antworten werden nicht still repariert.
  - `ExtractionService.run(upload_id)` speichert in neuer Tabelle **`extraktion`** (eigene Tabelle, `create_all` reicht,
    DB muss nicht gelöscht werden). `uploads.gewaehlter_typ` bleibt unverändert, **nach Paperless wird nichts geschrieben**.
- `services/deadlines.py`: relative Fristen rechnet der Code ab dem Dokumentdatum (Bekanntgabe +3 Tage, ab 2025 +4,
  Wochenende → Montag, **ohne Feiertage**). Berechnete Fristen nie „sicher“ (höchstens 0,7), Erklärung in `berechnung`.
- `reading_queue.py`: nach erfolgreichem Lesen läuft die Extraktion (`EXTRACT_AFTER_READ`, Standard an). Scheitert sie,
  bleibt der Upload durchsuchbar.
- Endpunkte (`api/extraction.py`): `GET /api/uploads/{id}/extraction`, `POST /api/uploads/{id}/extract` (nachholen, synchron,
  5 bis 45 s), `GET /api/review` (fertige Auswertungen im Format der Prüfansicht, Typ als erstes Feld: „sicher“, wenn er zur
  Wahl beim Upload passt).
- `config.py`: **`chat_model` und `extraction_model` = `google/gemma-4-26b-a4b`** (Entscheidung des Nutzers: „Gemma 4“).
  Ein Modell für beides, weil 32 GB RAM. In LM Studio mit **16.384 Tokens Kontext** laden (15,6 GB, 29 % RAM frei).
- Tests: `backend/tests/test_extraction.py` (11 Tests). **130 Backend-Tests grün.**
- Messwerkzeug `backend/tools/extraktion/messen.py` (Musterbescheide, keine Tokens). FATURA-Teil ist drin, nicht mehr nutzen.

**Frontend**
- Prüfen-Seite (`pages/ReviewPage.tsx`) holt echte Daten über `useReview` → `GET /api/review`. Beispieldaten
  `lib/reviewSamples.ts` gelöscht. Links das echte Dokument aus Paperless (wie Detailansicht), Lade-, Leer- und Fehlerzustand,
  Fristen ohne Datum zeigen die Regel, berechnete Fristen „Berechnet: …“. Entscheidungen werden **nicht gespeichert**
  (Hinweis auf der Seite). Kalenderknopf: Hinweis „kommt in Meilenstein 3“.
- typecheck, 55 Tests, build grün. **Noch nicht im Browser angesehen.**

**Sonstiges**
- `.gitignore`: neuer Ordner **`backend/data/privat/`** (nie ins Repo). Darin `musterbescheide/` (4 PDFs + `loesungen.json`)
  und `messung/extraktion/` (Ergebnisse, gelesene Muster zwischengespeichert). Regel des Nutzers: private Daten dürfen ins
  Projekt, aber nur in diesen ignorierten Ordner.

## Messungen (noch nicht in `docs/messungen.md` eingetragen)
Musterbescheide (4 Bescheide, 34 Prüfungen inkl. Typ, Lösungen von Hand). **Nicht blind**: frühere Prompts wurden darauf abgestimmt.
| Modell | Ergebnis | Zeit je Bescheid | Bemerkung |
|---|---|---|---|
| qwen3.5-9b, 16.000 Zeichen | 23/34, Typ 3/4 | 53 bis 62 s | Steuerbescheid: kaputtes JSON (0/7), Abgabenbescheid gekürzt |
| Gemma 4 26B-A4B, 16.000 Zeichen | 26/34, Typ 3/4 | 26 bis 38 s | 3 von 4 gekürzt |
| **Gemma 4 26B-A4B, 36.000 Zeichen** | **28/34**, Typ 3/4 | 29 bis 45 s | „Steuer“ statt „Behördenbescheid“ ist in der App eigentlich richtig → fair 29/34 |
| Alter Versuch (Gemma, mit Seitenbildern, abgestimmte Prompts) | 31/34 | 40 bis 120 s | nicht vergleichbar |

Verbliebene Fehler (Gemma): Datum Abgabenbescheid fehlt, Betreff zu lang, Fälligkeitstermin aus Zahlungsplan fehlt,
Absender als Postfach-Adresse, „Unterlagen nachreichen“ (Frist ohne Datum) nicht erkannt.
Kurztest (ein Satz, 3 Läufe): qwen3.5-9b erfand eine Kundennummer „00000000000“ und las 1.644,92 als 1,644; qwen3-30b und
Gemma richtig, Gemma auch bei der Fristart. Laden der großen Modelle 13 bis 14 s, erste Antwort danach 7 bis 10 s.
Musterbescheide neu lesen (LightOnOCR): 56 bis 94 s je Bescheid.

## Nächste Schritte (vom Nutzer so gewählt, in dieser Reihenfolge)
1. **Echt durchspielen.** Das Backend auf :8001 läuft noch mit altem Code (PID 14763, gestartet 15:54 von einer früheren
   Sitzung, ohne `--reload`). **Vor dem Neustart den Nutzer fragen** (Frage war gestellt, noch keine Antwort).
   Dann `POST /api/uploads/{1..5}/extract` (Uploads 2 bis 5 sind gelesen, 1 nie gelesen → 409 erwartet), Prüfen-Seite auf
   http://127.0.0.1:5174 ansehen. **Screenshots beim Nutzer erbitten** (1280 und 375 px), nicht selbst per Playwright.
   Hinweis: Steht `CHAT_MODEL` in `backend/.env`, gilt der Wert dort (Datei nicht lesen, Nutzer fragen).
   LM Studio: Gemma ist geladen (16.384 Kontext) plus `lightonocr-3-0.8b`. qwen3.5-9b wurde entladen.
2. **Fehlerlücken schließen** (aus der früheren Durchsicht): Lesen läuft weiter, wenn Paperless den Import als Duplikat
   ablehnt; Reranker-Download ohne Netz gibt 500 ohne deutsche Meldung; Upload-Seite fragt ohne Zeitlimit nach;
   `stop()` wartet nicht auf den Thread. Je Fehlerfall ein pytest-Test.
3. **Doku**: README, `docs/api.md` (3 neue Endpunkte), `docs/architektur.md` (Extraktion, Tabelle `extraktion`, Fristen),
   `docs/messungen.md` (Tabelle oben), `docs/tests.md`, `docs/design.md` (Prüfen echt). Attrappen ehrlich benennen
   (Prüfen speichert nicht, Kalender Attrappe, Feiertage fehlen).
4. **Durchsicht**: Advisor und Agent `reviewer`, Funde beheben.
5. **Commit nur auf Anweisung** (deutsch, „Backend: …“ / „Frontend: …“). Danach ZIP für Moodle (macht der Nutzer).

Bewusst verschoben: Regeln je Typ im Prompt (würden die Muster-Fehler angehen, aber auf denselben Mustern abgestimmt),
HyDE (Nutzer will es später noch machen, etwa 2 h inkl. ViDoRe-Messung ohne Tokens), Chat-Messung.

## Arbeitsweise, die der Nutzer will
- Plan → Advisor prüfen lassen → bauen → Ergebnis vom Advisor prüfen lassen. Kritik ehrlich weitergeben.
- Kurz antworten, Fachwörter erklären. Zeiten sofort melden. Vor jedem Richter-Lauf neue Paare und Tokens nennen.
  Token-Budget knapp, Subagenten sparsam.
- `backend/.env` nie lesen. Private Daten nur unter `backend/data/privat/` oder `/Users/abdullah/LokaleKI/`,
  Inhalte eigener Dokumente nicht in Antworten wiederholen.
- Gestaltung und alles, was Paperless verändert, vorher fragen. Prozesse, die man nicht selbst gestartet hat, nur nach
  Rückfrage beenden. Commit und Push nur auf Anweisung.
- Oberfläche läuft auf **:5174**, Port 5173 gehört einer anderen App des Nutzers (nicht anfassen).
- Eigene Dokumente des Nutzers: dok1 bis dok3 Jobcenter-Briefe, dok4 Gym-Vertrag, dok5 Arbeitsvertrag
  (`/Users/abdullah/LokaleKI/auswertung/dokumente/`, gelesener Text in `lesen/`). Nutzung für Tests erlaubt, Lösungsdatei fehlt.
