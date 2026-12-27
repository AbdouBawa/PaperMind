# W02 Kalender

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: fertig (2026-12-27), Ansicht im Browser und Import in echte Kalender offen

## Ziel

Alle Fristen, Termine und Aufgaben auf einer Seite, und auf Wunsch im eigenen Kalender.

## Entschieden (2026-12-27)

- Aussehen und Bibliothek wie in der Lernplattform: **FullCalendar 7** (`@fullcalendar/react`) mit den fertigen
  shadcn-Bausteinen von FullCalendar, Monats- und Wochenansicht.
- Ein Knopf „Exportieren“ wie dort.
- **Alle Einträge lassen sich bearbeiten und löschen.** Das hat dem Nutzer dort gefehlt.

## Ablauf

1. Der Kalender zeigt Aufgaben mit Fälligkeit, erkannte Termine (z. B. Arzttermin mit Uhrzeit) und eigene Einträge.
2. Ein Klick auf einen Eintrag öffnet ihn: bearbeiten, löschen, abhaken (bei Aufgaben), Dokument öffnen.
3. „Eintrag erstellen“ legt einen eigenen Termin an.
4. „Exportieren“ zeigt einen Abo-Link und den Download als `.ics`-Datei, mit kurzer Anleitung.

## Fertig, wenn

- [x] Monat und Woche, deutsch, Woche beginnt am Montag, Kalenderwochen sichtbar.
- [x] **Jeder** Eintrag lässt sich bearbeiten und nach einer Rückfrage löschen, auch von der KI erkannte.
- [x] Eine Aufgabe ist in Übersicht und Kalender dieselbe: Ändern an einer Stelle ändert beide.
- [x] Von der KI Gelöschtes kommt bei einer neuen Auswertung nicht wieder.
- [ ] Die `.ics`-Datei lässt sich in Apple Kalender und Google Kalender importieren. Aufbau und Zeitzone sind im Test
      geprüft, der Import selbst nicht, weil er den Kalender des Nutzers ändern würde.
- [x] „Neuen Link erstellen“ macht den alten Abo-Link ungültig.
- [x] Beim Blättern bleibt der Kalender stehen, bei einem Ladefehler gibt es „Erneut versuchen“
      (beides war in der Lernplattform zuerst ein Fehler).
- [ ] Auf 375 px Breite benutzbar. Gebaut (am Handy beginnt die Seite mit der Liste), im Browser noch nicht angesehen.

## Annahmen

- In der Lernplattform gehen Bearbeiten und Löschen laut Code nur bei eigenen Einträgen, nicht bei Unterrichtsstunden.
  Gemeint ist vermutlich genau das: Hier soll es bei **allen** Einträgen gehen.
- Der Abo-Link nützt anderen Geräten erst mit [N04](N04-anmeldung.md), vorher nur auf dem Mac selbst.
- Der Abo-Link klappt nur dort, wo PaperMind erreichbar ist, also im Heimnetz. **Google Kalender ruft Links aus dem
  Internet ab und erreicht PaperMind nicht**, dort bleibt der Download.
- Aufgaben und Fristen sind ganztägige Einträge, Termine haben eine Uhrzeit. Termine zu erkennen ist neu für die KI und
  wird wie jede KI-Änderung vorher und nachher gemessen.
- An der Lernplattform haben mehrere Personen gearbeitet. Übernommener Code wird im Arbeitsbericht als Quelle genannt.

## Nicht Teil davon

Änderungen aus dem fremden Kalender zurückholen, wiederkehrende Termine, Verschieben per Ziehen.
