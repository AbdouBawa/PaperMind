# F01 Scan-Ordner

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant
Deckt ab: F01, W03, N06, N08

## Ziel

Scannen genügt. Danach muss man in der App nichts mehr anklicken, damit ein Dokument gelesen, einsortiert und
durchsuchbar ist.

## Entschieden (2026-12-27)

- Neue Scans kommen über **einen Ordner**, den PaperMind überwacht. Hochladen auf der Seite bleibt zusätzlich.
- Dokumente, die direkt in Paperless landen, werden **nicht** von selbst übernommen (W04 entfällt).

## Ablauf

1. Scanner oder Handy legt eine PDF oder ein Bild in den Ordner.
2. PaperMind wartet, bis die Datei fertig geschrieben ist, und nimmt sie in den Eingang.
3. Lesen, Trennen ([F04](F04-stapel-trennen.md)), Auswerten ([F06](F06-angaben-speichern.md)), Ablage in Paperless.
4. Die Übersicht zeigt den Stand: „wird gelesen“, „fertig“ oder den Fehler mit „Erneut versuchen“.

## Fertig, wenn

- [ ] Eine PDF im Ordner erscheint ohne Klick als Dokument mit Typ, Person, Datum und Aufgaben.
- [ ] Eine Datei, die noch kopiert wird, wird nicht halb gelesen.
- [ ] Dieselbe Datei zweimal ergibt ein Dokument und einen Hinweis „schon vorhanden“.
- [ ] Falsches Format oder kaputte Datei: Sie wandert in den Unterordner `fehler`, die Übersicht zeigt den Grund.
- [ ] LM Studio oder Paperless aus: Die Datei wartet und wird später von selbst verarbeitet.
- [ ] Neustart mitten in der Arbeit: Es geht keine Datei verloren.
- [ ] Gemessen: Zeit für ein Dokument mit bis zu drei Seiten (Ziel N01: 60 Sekunden, siehe README).

## Annahmen

- Der Ordner liegt auf dem Mac und steht als Einstellung in `backend/.env`. Er ist **nicht** der `consume`-Ordner von
  Paperless, sonst greifen beide nach derselben Datei.
- Verarbeitete Dateien wandern in den Unterordner `erledigt` und werden nicht gelöscht.
- Den Typ wählt die KI. Beim Hochladen auf der Seite ist die Typwahl nur noch freiwillig.
- Paperless-AI bleibt aus, sonst ändern zwei KIs dieselben Titel und Schlagwörter.

## Nicht Teil davon

Eine eigene Handy-App, Abruf aus E-Mails, Einrichtung der Netzwerkfreigabe am Scanner (kommt als Anleitung ins README).
