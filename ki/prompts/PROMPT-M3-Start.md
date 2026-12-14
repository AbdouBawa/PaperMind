# Prompt: Start der nächsten Sitzung (nach Meilenstein 2)

Zum Einfügen in einen neuen Chat.

---

Lies `AGENTS.md`, dann `ki/uebergabe/UEBERGABE-M2-Abschluss.md` vollständig (Einzelheiten zur Extraktion stehen im
Vorgänger `ki/uebergabe/UEBERGABE-M2-Extraktion-Pruefen.md`).

Prüf mit `git status` und `backend/.venv/bin/pytest backend/tests -q`, ob die Übergabe zum Ist-Stand passt
(erwartet: 148 Backend-Tests grün, 58 Frontend-Tests, alles seit `0f5b08a` nicht committet).

**Zuerst fragen, bevor du etwas tust:**
1. Soll der aktuelle Stand committet werden? (deutsch, „Backend: …“ / „Frontend: …“, nur auf meine Anweisung)
2. Soll `CLAUDE.md` angepasst werden? Dort steht bei „Prüfen“ noch „erfundene Beispieldaten“.
3. Wie ist die Abnahme von M2 gelaufen, und was wurde für Meilenstein 3 vereinbart?

**Kandidaten für Meilenstein 3** (Reihenfolge entscheide ich):
- Prüfen speichern und nach Paperless zurückschreiben (Typ, Titel, Felder), mit Verlauf und Rückgängig.
  Vorher fragen, alles was Paperless verändert, braucht meine Zustimmung. Musterbescheide (IDs 1 bis 4) nie ändern.
- Erkannte Fristen als Aufgaben übernehmen, Kalender-Export (.ics), Feiertage.
- Zusammenfassung in der Detailansicht, Chat zu einem einzelnen Dokument.
- Chat bei Tabellen verbessern (z. B. Tabellen beim Chunken als „Beschriftung: Wert“), HyDE in der üblichen Variante
  messen (nur Vektorsuche, auf ViDoRe V3, ohne Cloud-Tokens).
- Knopf „Auswertung wiederholen“, Prüfen bei 375 px ansehen.
- Ausführliche Tests: Ideen in `ki/plaene/TESTS-SPAETER-M3.md`. Der Arbeitsbericht (ca. 10 Seiten) braucht Screenshots
  und Testergebnisse.

**Regeln:**
- Deutsch, kurz, einfach. Fachwörter erklären.
- Erst Plan, vom Advisor prüfen lassen, bauen, Ergebnis wieder prüfen lassen (Advisor und Agent `reviewer`).
- `backend/.env` nie lesen. Private Daten nur in `backend/data/privat/` oder außerhalb des Projekts. Inhalte eigener
  Dokumente nie in Antworten wiederholen. FATURA nicht verwenden.
- Modell: Gemma 4 (`google/gemma-4-26b-a4b`, 16.384 Kontext) in LM Studio. Zeiten jeder Messung sofort melden.
  Vor jedem Richter-Lauf (Cloud) neue Paare und Tokens nennen, Budget ist knapp.
- Oberfläche auf Port 5174, Port 5173 gehört einer anderen App. Nur selbst gestartete Prozesse beenden, das Backend auf
  8001 vor einem Neustart erst nach Rückfrage beenden, wenn es nicht von dir stammt.
- In Skripten `/usr/bin/grep` nutzen. Bei Python-Skripten mit Regex Raw-Strings verwenden (`\b` wurde schon einmal zum
  Steuerzeichen).
- Commit und Push nur auf meine Anweisung.
