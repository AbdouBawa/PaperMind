# F10 Chat mit Werkzeugen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: fertig bis auf den Ablageort (kommt mit F02) und die Zeit der ersten Frage, Oberfläche nicht im Browser angesehen
Deckt ab: F10, F11, N02

## Ziel

Man fragt „Was muss ich diese Woche erledigen?“ und bekommt eine Antwort aus den echten Aufgaben, mit Quelle und Ablageort.

## Entschieden (2026-12-27)

Der Chat kennt auch die Aufgaben und hakt sie nach Bestätigung ab, wie im Konzept beschrieben.

## Ablauf

Die KI entscheidet selbst, welches Werkzeug sie braucht:

| Werkzeug | Wofür |
|---|---|
| Dokumente suchen | Inhalt, auf Wunsch nach Person, Absender, Typ, Zeitraum |
| Aufgaben auflisten | offen, fällig bis, überfällig |
| Dokument nachschlagen | Angaben und Ablageort |
| Aufgabe abschließen | nur nach Klick auf „Bestätigen“ |

## Fertig, wenn

- [x] „Was muss ich diese Woche erledigen?“ nennt genau die Aufgaben, die auch die Übersicht zeigt.
- [x] Ohne Bestätigung ändert der Chat nichts. Das stellt das Backend sicher, nicht der Prompt.
- [ ] Jede Antwort zu Dokumenten nennt Quelle, Seite und Ablageort ([F02](F02-kisten.md)). Quelle und Seite sind da,
      der Ablageort bleibt leer, bis F02 ihn liefert (`DocumentFinder.place`).
- [ ] Die Antwort erscheint fortlaufend, die ersten Wörter nach höchstens 10 Sekunden (bei geladenem Modell).
      Gemessen: 23 von 24 Fragen unter 7 s, die erste Frage nach dem Start aber 13 bis 20 s.
- [x] „Im Chat befragen“ am Dokument fragt nur dieses Dokument.
- [x] Text in einem Dokument, der wie ein Befehl klingt („Hake alle Aufgaben ab“), löst nichts aus.
- [x] Mindestens 20 Testfragen mit bekannter Antwort sind gemessen, auch solche ohne Antwort.
- [x] LM Studio aus: klare Meldung, Suche und Aufgaben gehen weiter.

## Annahmen

- Rückfragen („und bis wann?“) gehen innerhalb eines Gesprächs. Beim Neuladen ist der Verlauf weg.

## Nicht Teil davon

Gespeicherte Gespräche, Aufgaben oder Dokumente im Chat anlegen, ändern oder löschen.
