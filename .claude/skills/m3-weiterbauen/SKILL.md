---
name: m3-weiterbauen
description: Baut die freigegebenen Funktionen von Meilenstein 3 nacheinander selbstständig fertig (Migrationen, bauen, prüfen, Doku, Commit) und macht beim letzten Stand weiter. Nur auf Aufruf des Nutzers.
disable-model-invocation: true
---

# Meilenstein 3 selbstständig fertigbauen

Der Nutzer hat am 2026-12-27 im Chat alle zehn Funktionen samt Annahmen freigegeben, lokale Commits je fertiger
Funktion erlaubt und Alembic mit Sicherung gewählt. Das ist die „Anweisung“, die `AGENTS.md` für Commits verlangt.
**Nicht** erlaubt sind Push, Arbeit auf `main` und alles unter „Harte Grenzen“.

Der Lauf soll ohne Rückfragen durchgehen. Stand, offene Fragen und Messwerte stehen in
`ki/uebergabe/UEBERGABE-M3-Automatik.md`. Diese Datei zuerst lesen und nach jedem Schritt aktualisieren, damit eine
neue Sitzung oder ein neuer Aufruf genau dort weitermacht.

## 1. Start (der Nutzer ist noch da)

1. `git status` und Branch prüfen: `m3-leitplanken`, sauber. Liegen fremde Änderungen da, nicht anfassen, sondern fragen.
2. `npm run check` muss grün sein.
3. Dienste nach `.claude/skills/app-starten/SKILL.md` prüfen und Fehlendes starten. LM Studio: `~/.lmstudio/bin/lms`.
   Geht ein Dienst nicht an: trotzdem bauen, die Prüfung mit echten Daten als offen notieren.
4. **Alles, was eine Nachfrage auslöst, jetzt gebündelt:** Lege fest, welche neuen Themenordner nötig sind (z. B. Personen,
   Kalender, Kisten, Anmeldung), und trage sie mit dem Edit-Werkzeug in `frontend/.oxlintrc.json`, `backend/pyproject.toml`
   und, wo nötig, `backend/tests/test_leitplanken.py` ein. Nur neue Themen und ihre Richtung ergänzen, nichts lockern,
   keine Ausnahme hinzufügen. Verlangt import-linter den Ordner schon, lege ein leeres Paket mit Beschreibung an.
5. Dem Nutzer in zwei Sätzen sagen, dass er jetzt weggehen kann. Ohne Antwort abzuwarten weiterbauen.

## 2. Reihenfolge

0. Alembic (Einzelheiten unten)
1. F14 Personen, 2. F06 Angaben speichern, 3. F07 Aufgaben, 4. W02 Kalender, 5. F01 Scan-Ordner, 6. F04 Stapel trennen,
7. F02 Kisten, 8. F10 Chat, 9. F12 Dokumente finden, 10. N04 Anmeldung

Trägt eine Datei in `docs/features/` nicht `Freigabe: ja`, überspringen und melden. Freigaben nie selbst setzen.

## 3. Ablauf je Funktion

1. Funktionsdatei ganz lesen, dazu den betroffenen Code und `docs/architektur.md`. Stand auf „in Arbeit“.
2. Kurzer Plan mit Datenfluss und Fehlerfällen in die Übergabe-Datei (höchstens zehn Zeilen).
3. Backend mit Tests, dann Oberfläche. Bausteine aus `components/ui/` und fertige Bibliotheken statt Eigenbau.
4. Einmal echt durchspielen, gegen ein eigenes Backend auf Port 8002 mit einer **Kopie** der Datenbank (`DATABASE_URL`)
   und erfundenen Testdateien aus `docs/testdaten/`.
5. `npm run check`, danach den Agenten `reviewer` auf die Änderung ansetzen. Echte Funde beheben, erneut prüfen.
6. In der Funktionsdatei nur Punkte abhaken, die ein Test oder ein echter Durchlauf belegt. Offenes bleibt offen und
   bekommt einen Satz, warum. Stand, README und `docs/` nachziehen.
7. Commit („Backend: …“, „Frontend: …“ oder „Funktion: …“, mit der üblichen Co-Authored-By-Zeile). Dann sofort weiter.

Aussehen: Ist ein Browser-Werkzeug da, bei 1280 und 375 px ansehen. Sonst kein Playwright einrichten, sondern
die Seite in die Liste „Vom Nutzer anzusehen“ schreiben.

## 4. Wenn etwas unklar ist oder hakt

- Steht die Antwort in der Funktionsdatei, `docs/entscheidungen.md` oder im Code: danach handeln, nicht fragen.
- Sonst die vorsichtigste umkehrbare Lösung nehmen und unter „Offene Fragen“ notieren.
- Derselbe Fehler nach drei verschiedenen Ansätzen: Eigene Änderungen mit `git stash push -u -m "<Nr.> unfertig"` weglegen,
  Ursache notieren, mit der nächsten Funktion weitermachen, die nicht darauf aufbaut.
- Lehnt eine Berechtigung etwas ab: nicht auf anderem Weg versuchen, notieren, weiter.

## 5. Harte Grenzen

- `backend/.env` nie lesen, ändern oder ausgeben. Neue Einstellungen bekommen einen sicheren Standard in
  `backend/app/config.py` und eine Zeile im README. Eintragen macht der Nutzer.
- In Paperless nichts löschen. Musterbescheide (IDs 1 bis 4) nie ändern, das sichert ein Test im Backend ab. Testuploads
  nur mit Präfix `[PaperMind-Test]` und so wenige wie möglich. Das API-Schema nachsehen, nicht raten.
- Private Ordner (`/Users/abdullah/LokaleKI/daten/eigene/`, `backend/data/privat/`) nicht öffnen. Keine Cloud-Dienste,
  nichts Kostenpflichtiges, keine Dokumentinhalte nach außen.
- Prüfungen nicht umgehen oder lockern. Nur selbst gestartete Prozesse beenden, Port 5173 gehört einer anderen App.
- Kein `git push`, `reset --hard`, `checkout .` oder `clean`.

## 6. Besonderheiten

- **Alembic:** Der heutige Aufbau wird die erste Migration, eine vorhandene Datenbank wird darauf gesetzt, ohne Daten
  anzufassen. Vor jeder Migration kopiert das Backend die Datei nach `backend/data/papermind-sicherung-<Zeit>.db`
  (über die SQLite-Sicherung, nicht mit `cp` im Betrieb). Erst an einer Kopie testen, Zeilen je Tabelle vorher und nachher
  zählen. Sicherungen nie löschen. Die Tabelle `chunk_fts` bleibt erhalten. `AGENTS.md` („keine Migrationen“) anpassen.
- **F06:** Das Eintragen nach Paperless ohne Klick kommt hinter einen Schalter, **Standard aus**. Messen, wie oft eine
  „sichere“ Angabe falsch ist, Zahl in `docs/messungen.md` und in die Übergabe. Einschalten nur der Nutzer. Der Punkt
  „ohne Klick eingetragen“ gilt mit eingeschaltetem Schalter im Test als belegt. Die Rückfrage an den Nutzer bleibt offen.
- **F01:** Ohne eingestellten Ordner ist die Überwachung aus. Zum Testen einen Ordner im Scratchpad nehmen.
- **W02, F04, F10:** Neue KI-Schritte sind freigegeben, soweit die Datei sie nennt. Bestehende Prompts und Modelle nur
  ändern, wenn eine Funktion es ausdrücklich verlangt, und dann vorher und nachher messen. Andere Ideen nur in
  `docs/ki-verbesserungen.md` eintragen. Für die Lernplattform gilt: nur lesen.
- **N04:** Das echte Passwort setzt der Nutzer. Tests nutzen ein erfundenes. Das Backend nicht im Heimnetz öffnen. Prüfungen
  am echten Handy bleiben offen.

## 7. Ende

Erst aufhören, wenn alle zehn Funktionen fertig oder mit Grund zurückgestellt sind. Dann `npm run check`, selbst gestartete
Dienste beenden und kurz auf Deutsch berichten: was fertig ist, was nicht und warum, Messwerte, offene Fragen, was der
Nutzer ansehen, eintragen oder einschalten muss, neue Einträge in `docs/ki-verbesserungen.md`. Schritt 6 des alten Plans
(Automatik, die von selbst Fehler sucht und repariert) nur vorschlagen, nicht einrichten.
