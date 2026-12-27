# F06 Angaben erkennen, prüfen und speichern

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant (Erkennen ist fertig, Speichern fehlt)
Deckt ab: F06, W01

## Ziel

Typ, Absender, Person, Datum und Betrag stehen von selbst am Dokument. Der Mensch sieht nur, was unsicher ist.

## Entschieden (2026-12-27)

Sicheres wird sofort gespeichert, Unsicheres wartet auf „Prüfen“. Jede Änderung lässt sich zurücknehmen.
Mit der Freigabe ersetzt das Entscheidung 22 („Nichts nach Paperless schreiben, bevor ein Mensch geprüft hat“).

## Ablauf

1. Nach der Auswertung schreibt das Backend die sicheren Angaben nach Paperless.
2. Ist etwas unsicher, erscheint das Dokument unter „Prüfen“, neben dem Original. Übernehmen, Ändern oder Verwerfen
   wird sofort gespeichert.
3. Am Dokument zeigt ein Verlauf, wer was wann geändert hat (KI oder Mensch), mit „Zurücknehmen“.

## Fertig, wenn

- [ ] Ein Dokument mit nur sicheren Angaben ist ohne Klick vollständig in Paperless eingetragen.
- [ ] Entscheidungen unter „Prüfen“ überstehen das Neuladen der Seite.
- [ ] Zurücknehmen stellt den alten Wert in PaperMind und in Paperless wieder her.
- [ ] Was ein Mensch gesetzt hat, überschreibt die KI nie, auch nicht bei einer neuen Auswertung.
- [ ] Paperless aus: Die Änderung wartet und wird nachgeholt, die Seite sagt das.
- [ ] Zusammenfassung und erkannte Angaben stehen auch auf der Detailseite und lassen sich dort korrigieren.
- [ ] Die Musterbescheide (IDs 1 bis 4) werden nicht verändert.
- [ ] **Vor dem Einschalten gemessen:** Wie oft ist eine „sichere“ Angabe falsch? Heute heißt „sicher“ nur „steht so im
      Text“, der Wert kann trotzdem im falschen Feld stehen. Der Nutzer sieht die Zahl und entscheidet dann.

## Annahmen

- Unter „Prüfen“ landet ein Dokument, wenn Typ, Absender, Person oder Datum fehlt oder unsicher ist, oder wenn eine Frist
  unsicher ist. Fehlt nur der Betrag, ist das kein Grund (ein Arztbrief hat keinen).
- Titel und Zusammenfassung formuliert die KI selbst, sie sind nie „im Text belegt“. Sie werden trotzdem gleich
  gespeichert und als „von der KI“ gekennzeichnet, sonst müsste man jedes Dokument prüfen.
- „Automatisch sortiert“ heißt: Die Seite „Dokumente“ gruppiert und filtert nach Typ, Person und Datum
  ([F12](F12-dokumente-finden.md)). Es entstehen keine Ordner auf der Festplatte.

## Nicht Teil davon

Neue Dokumenttypen, bessere Prompts oder Modelle (das wird gemeldet, nicht nebenbei geändert).
