# Funktionen: was PaperMind können soll

Diese Liste ist der Maßstab für Meilenstein 3. Grundlage sind die Anforderungen aus dem Konzept (Übung 1, Tabelle 4)
und die Wünsche des Nutzers. Stand: 2026-12-27, am Code geprüft, nicht an der laufenden App.

**So wird gearbeitet:** Jede Funktion bekommt vor dem Bauen eine eigene Datei `docs/features/<ID>-<name>.md` nach
[VORLAGE.md](VORLAGE.md). Gebaut wird erst, wenn dort `Freigabe: ja` steht. Das setzt nur der Mensch.

## Aus dem Konzept

| ID | Funktion | Vorrang | Stand | Was fehlt |
|---|---|---|---|---|
| F01 | PDF automatisch aus einem überwachten Ordner importieren | Muss | **fehlt** | Dateien kommen nur über die Seite „Hochladen“ hinein |
| F02 | Kisten- und Blattnummer je Seite speichern | Muss | **fehlt** | kein Feld in der Datenbank |
| F03 | Texterkennung für jede Seite | Muss | fertig | nur für Uploads über PaperMind |
| F04 | Scan-Stapel automatisch in Dokumente trennen | Muss | **fehlt** | eine Datei ist heute immer ein Dokument |
| F05 | Trennung von Hand korrigieren | Muss | **fehlt** | hängt an F04 |
| F06 | Absender, Empfänger, Datum, Typ, Zusammenfassung erkennen | Muss | teilweise | erkannt und angezeigt, aber „Prüfen“ speichert nichts |
| F07 | Handlungsbedarf erkennen und als Aufgabe mit Frist anlegen | Muss | teilweise | Fristen werden erkannt, aber keine Aufgaben daraus |
| F08 | Dashboard mit offenen Aufgaben nach Fälligkeit | Muss | fertig | |
| F09 | Aufgaben abhaken, bearbeiten, von Hand anlegen | Muss | teilweise | Bearbeiten kann das Backend, die Oberfläche nicht |
| F10 | Fragen in natürlicher Sprache stellen | Muss | fertig | schwach bei Tabellen (siehe [KI-Verbesserungen](../ki-verbesserungen.md)) |
| F11 | Antworten nennen Quelle **und Ablageort** | Muss | teilweise | Quelle ja, Ablageort hängt an F02 |
| F12 | Filtern nach Absender, Person, Typ, Zeitraum | Soll | teilweise | Typ und Zeitraum ja, Absender und Person fehlen |
| F13 | Wöchentliche Zusammenfassung per E-Mail oder Push | Soll | fehlt | |
| F14 | Mehrere Haushaltsmitglieder als Empfänger verwalten | Soll | fehlt | Empfänger ist nur ein Textfeld |
| F15 | Sprachmodell austauschbar | Kann | fertig | Wahl im Chat gilt bis zum Neustart |

Weitere Zusagen aus dem Konzept, die noch fehlen: Chat mit Werkzeugen (Aufgaben abfragen und abschließen),
gestreamte Antworten (N02), Anmeldung (N04), Start aller Dienste mit einem Docker-Befehl (N09, vorhanden, ungetestet),
Messung der Fristen an 50 Dokumenten (N03).

## Wünsche des Nutzers

| ID | Funktion | Stand | Gehört zu |
|---|---|---|---|
| W01 | Dokumente werden automatisch nach Typ, Person und Datum sortiert | fehlt | F06, F14 |
| W02 | Kalender mit erkannten Terminen, Fristen und Aufgaben | fehlt (Knopf ist Attrappe) | F07 |
| W03 | Mit dem Handy scannen, alles Weitere läuft von selbst | fehlt | F01, N06 |
| W04 | Dokumente, die direkt in Paperless landen, auch lesen und auswerten | fehlt (nur einzeln per API) | F01 |

## Bewusst anders als im Konzept

Diese Abweichungen gehören mit Begründung in den Arbeitsbericht.

| Konzept | Gebaut | Grund |
|---|---|---|
| Tesseract | LightOnOCR über Docling | an echten Seiten gemessen, siehe [messungen.md](../messungen.md) |
| PostgreSQL mit pgvector | SQLite, Vektoren mit numpy, FTS5 | reicht für tausende Abschnitte, kein weiterer Dienst |
| Ollama | LM Studio | läuft auf dem Mac |
| Redis und eigener Worker | ein Hintergrund-Thread im Backend | das Lesemodell schafft ohnehin nur ein Dokument auf einmal |
| eigene Dateiablage | Paperless-ngx als Archiv | Ablage und Volltext sind dort erprobt |
