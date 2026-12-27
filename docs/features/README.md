# Funktionen: was PaperMind können soll

Diese Liste ist der Maßstab für Meilenstein 3. Grundlage sind die Anforderungen aus dem Konzept (Übung 1, Tabellen 4 und 5)
und die Entscheidungen des Nutzers vom 2026-12-27. Der Stand ist am Code geprüft, nicht an der laufenden App.

**So wird gearbeitet:** Jede Funktion hat eine Datei nach [VORLAGE.md](VORLAGE.md). Gebaut wird erst, wenn dort
`Freigabe: ja` steht. Das setzt nur der Mensch. Nicht Besprochenes steht in jeder Datei unter „Annahmen“.

## Reihenfolge

Zuerst kommt, worauf anderes aufbaut: Personen vor dem Speichern, Speichern vor Aufgaben, Aufgaben vor dem Kalender.
Alle Funktionen sind freigegeben (Nutzer, 2026-12-27). Vor Nr. 2 kommen **Datenbank-Migrationen** (Alembic), weil fast
jede Funktion neue Felder anlegt und die vorhandenen Daten bleiben sollen. Das passt nur, solange die Abgabe weit weg ist
(Nutzer: „später“, kein Datum bekannt). **Wird es knapp, gehen F01, F04 und F02 vor**, denn diese Muss-Funktionen fehlen ganz.

| Nr. | Datei | Deckt ab | Vorrang | Stand heute |
|---|---|---|---|---|
| 1 | [U01 Seitenaufbau](U01-seitenaufbau.md) | Wunsch | | gebaut, Kalender und Einstellungen füllen sich mit den anderen Funktionen |
| 2 | [F14 Personen](F14-personen.md) | F14, W01 | Soll | fertig (2026-12-27) |
| 3 | [F06 Angaben speichern](F06-angaben-speichern.md) | F06, W01 | **Muss** | fertig, Eintragen ohne Klick noch aus |
| 4 | [F07 Aufgaben aus Fristen](F07-aufgaben.md) | F07, F09 | **Muss** | fertig |
| 5 | [W02 Kalender](W02-kalender.md) | W02 | Wunsch | fertig, im Browser noch nicht angesehen |
| 6 | [F01 Scan-Ordner](F01-scan-ordner.md) | F01, W03 | **Muss** | fertig (2026-12-27), ohne echten Scanner geprüft |
| 7 | [F04 Stapel trennen](F04-stapel-trennen.md) | F04, F05 | **Muss** | fertig (2026-12-27) |
| 8 | [F02 Kiste und Blatt](F02-kisten.md) | F02, F11 | **Muss** | gebaut, im Browser noch nicht angesehen |
| 9 | [F10 Chat mit Werkzeugen](F10-chat.md) | F10, F11, N02 | **Muss** | fertig, erste Frage nach dem Start zu langsam |
| 10 | [F12 Dokumente finden](F12-dokumente-finden.md) | F12, W01 | Soll | gebaut, im Browser und mit echtem Paperless noch nicht angesehen |
| 11 | [N04 Anmeldung](N04-anmeldung.md) | N04, N07 | Konzept | gebaut, Prüfung am Handy offen |
| 12 | [W05 Briefe an mehrere Personen](W05-familienbriefe.md) | Wunsch | Wunsch | gebaut, im Browser und mit echten Briefen noch nicht angesehen |
| 13 | [W06 Eigene Dokumenttypen](W06-eigene-dokumenttypen.md) | Wunsch | Wunsch | freigegeben, in Arbeit |

## Schon fertig

| ID | Funktion | Bemerkung |
|---|---|---|
| F03 | Texterkennung für jede Seite | nur für Uploads über PaperMind |
| F08 | Übersicht mit offenen Aufgaben nach Fälligkeit | |
| F15 | Sprachmodell austauschbar | Wahl in der App bleibt gespeichert |

## Bewusst weggelassen

| ID | Was | Grund |
|---|---|---|
| F13 (Soll) | wöchentliche Zusammenfassung per Mail oder Push | Übersicht und Kalender genügen (Nutzer, 2026-12-27) |
| W04 | Dokumente, die direkt in Paperless landen, von selbst übernehmen | Scans kommen über den Scan-Ordner (Nutzer, 2026-12-27) |

## Anforderungen an das Ganze (Konzept, Tabelle 5)

| ID | Ziel | Stand |
|---|---|---|
| N01 | Dokument bis drei Seiten in 60 Sekunden fertig | ein Dokument 33,5 s (Paperless nachgebaut), zwei Dokumente auf drei Seiten 62 und 70 s (echt, siehe F01) |
| N02 | Chat-Antwort in 10 Sekunden, fortlaufend | erstes Wort im Median nach 4,7 s, fortlaufend seit F10, die erste Frage nach dem Start dauert 13 bis 20 s |
| N03 | 90 % der Fälligkeiten in 50 Dokumenten richtig | nicht gemessen, es fehlen 50 Testdokumente mit Lösung |
| N05, N10 | alles lokal, keine laufenden Kosten | erfüllt |
| N06 | vom Scan bis zur Übersicht kein Klick | mit F01, F04, F06 |
| N08 | Fehlgeschlagenes wird wiederholt, nichts geht verloren | teilweise, siehe F01 |
| N09 | alle Dienste mit einem Befehl | `npm start` ja, Docker Compose ungetestet |

## Bewusst anders als im Konzept

Diese Abweichungen gehören mit Begründung in den Arbeitsbericht.

| Konzept | Gebaut | Grund |
|---|---|---|
| Tesseract | LightOnOCR über Docling | an echten Seiten gemessen, siehe [messungen.md](../messungen.md) |
| PostgreSQL mit pgvector | SQLite, Vektoren mit numpy, FTS5 | reicht für tausende Abschnitte, kein weiterer Dienst |
| Ollama | LM Studio | läuft auf dem Mac |
| Redis und eigener Worker | ein Hintergrund-Thread im Backend | das Lesemodell schafft ohnehin nur ein Dokument auf einmal |
| eigene Dateiablage | Paperless-ngx als Archiv | Ablage und Volltext sind dort erprobt |
