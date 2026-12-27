# F07 Aufgaben aus Fristen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: fertig (2026-12-27), bis auf den Kalender (W02) und die Ansicht am Handy
Deckt ab: F07, F09

## Ziel

Keine Frist geht verloren. Was ein Brief verlangt, steht von selbst in der Aufgabenliste.

## Entschieden (2026-12-27)

Jede erkannte Frist wird sofort eine Aufgabe. Unsichere sind mit „bitte prüfen“ markiert.

## Ablauf

1. Die Auswertung erkennt „zahlen bis 15.01.“ und legt eine Aufgabe mit Fälligkeit und Link zum Dokument an.
2. Die Übersicht zeigt sie nach Fälligkeit, markierte mit dem Hinweis „bitte prüfen“ und dem Rechenweg.
3. Abhaken, bearbeiten (Text, Datum, Priorität) oder löschen geht direkt in der Liste.

## Fertig, wenn

- [ ] Eine erkannte Frist steht ohne Klick als Aufgabe in Übersicht und Kalender. Übersicht fertig, der Kalender kommt
      mit [W02](W02-kalender.md).
- [x] Berechnete Fristen („innerhalb eines Monats“), Daten in der Vergangenheit und Fristen ohne Datum sind markiert.
- [x] Bearbeiten oder „Stimmt so“ entfernt die Markierung.
- [x] Eine neue Auswertung desselben Dokuments erzeugt keine doppelten Aufgaben und ändert nichts, was ein Mensch
      bearbeitet, abgehakt oder gelöscht hat.
- [ ] Aufgaben lassen sich in der Oberfläche bearbeiten, auch auf 375 px Breite. Gebaut (Dialog, am Handy unten
      angeheftet), im Browser muss es der Nutzer noch ansehen.

## Annahmen

- Fristen ohne Datum werden Aufgaben ohne Fälligkeit und stehen am Ende der Liste.
- Schon ausgewertete Dokumente bekommen ihre Aufgaben einmalig nachgetragen, ohne die Musterbescheide in Paperless zu ändern.

## Nicht Teil davon

Wiederkehrende Aufgaben, Erinnerungen per Mail oder Push (F13 ist weggelassen), Feiertage bei berechneten Fristen.
