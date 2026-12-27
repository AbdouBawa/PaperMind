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
| 1 | F14 Personen | fertig | `1c6478a` |
| 2 | F06 Angaben speichern | fertig | `5799942` |
| 3 | F07 Aufgaben aus Fristen | fertig | `e82a6c8` |
| 4 | W02 Kalender | fertig | `0619e54` |
| 5 | F01 Scan-Ordner | fertig | `851b122`, Nachbesserung mit Nr. 6 |
| 6 | F04 Stapel trennen | fertig | `b4974d5`, Nachbesserung mit Nr. 7 |
| 7 | F02 Kisten | fertig | `82722d1` |
| 8 | F10 Chat mit Werkzeugen | fertig | `69943ca`, Nachbesserung mit Nr. 7 |
| 9 | F12 Dokumente finden | fertig | `45beebd` |
| 10 | N04 Anmeldung | fertig | `8533358` |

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
- F06: Prüfen (neu aufgebaut, speichert sofort) und Detailseite → Angaben mit Verlauf und „Zurücknehmen“.
- F07: Übersicht und Detailseite → Aufgaben: „Bitte prüfen“ mit Rechenweg, „Stimmt so“, Stift öffnet den Dialog.
- W02: Kalender als Monat, Woche, Liste, Eintrag anklicken, „Neuer Termin“, „Exportieren“. Datei einmal in Apple Kalender
  einlesen.
- F12: Dokumente filtern (Person, Absender, Typ, Zeitraum) und gruppieren, 1280 und 375 px. Auch das Tempo mit echtem
  Paperless und vielen Dokumenten.
- N04: Anmeldung und Abmelden, einmal vom Handy im Heimnetz.
- F01: Übersicht, während ein Scan ankommt: „In Arbeit“, „Neu angekommen“, „Erneut versuchen“. Einmal mit echtem Scanner.
- F04: Prüfen mit einem wartenden Stapel (Trennung anklicken, auch mit Tab und Leertaste, auch bei 375 px) und
  Detailseite → „Teilen oder verbinden“.
- F10: Chat mit Quellen, „Hak … ab“ mit „Bestätigen“, Detailseite → „Im Chat befragen“.
- F02: Einstellungen → Kisten, Detailseite → Ablageort mit Stift, Ablageort an den Aufgaben.

## Vom Nutzer einzutragen oder einzuschalten

- Beim ersten Start mit dem neuen Stand ändert das Backend den Aufbau der echten Datenbank und legt vorher eine Kopie
  `backend/data/papermind-sicherung-<Zeit>.db` an. Mit einer Kopie der Datenbank geprüft (gleiche Zeilenzahlen).
- F06: `PAPERLESS_AUTO_WRITE=true` in `backend/.env` trägt sichere KI-Angaben ohne Klick in Paperless ein. Standard aus.
  Vorher den Messwert unten ansehen.
- F01: Ordner anlegen, `SCAN_FOLDER=/Users/…/Scans` in `backend/.env` eintragen, Freigabe für den Scanner einrichten
  (README, „Scan-Ordner einrichten“). Scannt er beidseitig: `SCAN_DUPLEX=true`.
- F02: in den Einstellungen die erste Kiste anlegen, bevor der erste Stapel gescannt wird.
- N04: `npm run passwort`, danach `npm run restart -- heimnetz` für den Zugriff vom Handy.
- In Paperless liegen zwölf Testdokumente dieser Sitzung (IDs 13 bis 24) mit `[PaperMind-Test]` im Titel, zwei davon mit
  `[ersetzt]`. Löschen
  macht der Nutzer.

## Offene Fragen

- Darf innerhalb eines Themas eine Regel verbieten, dass Aufrufe und Logik die Oberfläche importieren?
  (`docs/entscheidungen.md`, Eintrag 27)
- Abgabetermin von Meilenstein 3 ist nicht bekannt. Bis er feststeht, gilt die Reihenfolge oben.

- Ein Scan, dessen Kopieren länger als 30 s stockt, könnte zu früh nach `fehler` wandern. Bricht Paperless bei einem
  einzelnen Dokument immer die Verbindung ab, wird endlos wiederholt. Beides ist vermutet, nicht nachgestellt.
- Chat: Der Titel einer Aufgabe stammt aus dem Dokument und könnte beeinflussen, *welche* Aufgabe zum Abhaken
  vorgeschlagen wird. Bestätigen muss immer der Mensch.
- Automatik, die selbst Fehler sucht und behebt (Schritt 6 des alten Plans): nur ein Vorschlag, nicht gebaut.

## Messwerte

- F06: 1 von 51 „sicheren“ Angaben falsch, Typ bei 16 von 17 richtig (`docs/messungen.md`, Abschnitt 8).
- W02: 9 von 9 Terminen erkannt, keine erfundenen, Fristen unverändert 9 von 9 (Abschnitt 9).
- F04: 22 von 24 Stellen richtig, 0 falsch, 0 fehlend, 2 unsicher, mit echtem Lesen (Abschnitt 11).
- F10: 20 von 24 Fragen richtig, nach Korrekturen auch die vier falschen, aber kein zweiter voller Lauf (Abschnitt 10).
- F01: mit echtem Paperless zwei Dokumente auf drei Seiten nach 62 und 70 s.
