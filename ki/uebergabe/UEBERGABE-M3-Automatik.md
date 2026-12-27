# Übergabe: Meilenstein 3 selbstständig fertigbauen

Wird vom Skill `m3-weiterbauen` gelesen und nach jedem Schritt aktualisiert. Ablauf und Grenzen stehen dort
(`.claude/skills/m3-weiterbauen/SKILL.md`).

## Schon erledigt (Branch `m3-leitplanken`, nichts davon gepusht)

- Prüfungen, Git-Hooks und CI (bis `2c05e6e` gepusht), Funktionsdateien (`d8563ab`), Umbau nach Themen (`a73e8c6`)
- U01 Seitenaufbau (`c6cbaaf`). Vom Nutzer noch nicht angesehen.

## Entscheidungen des Nutzers (2026-12-27)

- Alle zehn Funktionen samt Annahmen freigegeben.
- Lokal committen, ein Commit je fertiger Funktion, kein Push.
- Datenbank: Alembic, vorher Sicherung, vorhandene Daten bleiben.

## Stand

| Nr. | Was | Stand | Commit |
|---|---|---|---|
| 0 | Alembic | fertig | `f8b5efa` |
| 1 | F14 Personen | fertig | „Funktion: Personen“ |
| 2 | F06 Angaben speichern | offen | |
| 3 | F07 Aufgaben aus Fristen | offen | |
| 4 | W02 Kalender | offen | |
| 5 | F01 Scan-Ordner | offen | |
| 6 | F04 Stapel trennen | offen | |
| 7 | F02 Kisten | offen | |
| 8 | F10 Chat mit Werkzeugen | offen | |
| 9 | F12 Dokumente finden | offen | |
| 10 | N04 Anmeldung | offen | |

## Plan der laufenden Funktion

Nr. 1 F14: Empfänger aus der Auswertung → `persons/names.py` (feste Regeln) → vorhandene Person, neue Person oder
Rückfrage in `dokument_person`. Rückfrage unter „Prüfen“, Verwalten unter „Einstellungen“, Person an der Detailseite.
Altbestand wird beim Start nachgetragen. Fehlerfälle: Firma, Paar, nur Initiale, unsicher gelesen → immer Rückfrage.

## Laufender Betrieb (für das Ende)

Von dieser Automatik gestartet, am Ende beenden: OrbStack (`open -a OrbStack`), Container `paperless-paperless-1` und
`paperless-redis-1`, LM-Studio-Server und Modelle. Mit OrbStack kam `supabase_analytics_lernplattform` von selbst hoch
(gehört zur Lernplattform, nicht anfassen). Durchspielen immer mit `DATABASE_URL`, `INBOX_DIR` und
`UPLOAD_TITLE_PREFIX="[PaperMind-Test] "` auf Port 8002. Neuer Code lief nie gegen die echte Datenbank.

Neue Themen stehen in `.oxlintrc.json` und `pyproject.toml` (nur ergänzt): Backend `scan_folder`, `splitting`, `records`,
`calendar`, `persons`, `boxes`, `auth`. Oberfläche `persons`, `boxes`, `splitting`, `scans`, `auth`, `calendar`, `records`.

## Vom Nutzer anzusehen

- U01: Übersicht (Kennzahlen stehen unten), Kopf mit „Hochladen“ und Zahnrad, Kalender in Grün. Dokumente, Detailseite und
  Modellwahl sind noch nicht mit echten Daten geprüft.
- F14: Einstellungen → Personen (umbenennen, zusammenführen, löschen im Dialog), Prüfen → „Wem gehört das Dokument?“,
  Detailseite → Person. Je 1280 und 375 px.

## Vom Nutzer einzutragen oder einzuschalten

- Beim ersten Start mit dem neuen Stand ändert das Backend den Aufbau der echten Datenbank und legt vorher eine Kopie
  `backend/data/papermind-sicherung-<Zeit>.db` an. Mit einer Kopie der Datenbank geprüft (gleiche Zeilenzahlen).

## Offene Fragen

- Darf innerhalb eines Themas eine Regel verbieten, dass Aufrufe und Logik die Oberfläche importieren?
  (`docs/entscheidungen.md`, Eintrag 27)
- Abgabetermin von Meilenstein 3 ist nicht bekannt. Bis er feststeht, gilt die Reihenfolge oben.

## Messwerte

(leer)
