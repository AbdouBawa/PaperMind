# U01 Seitenaufbau und fertige Bausteine

Freigabe: nein
Stand: geplant

## Ziel

Jede Seite beantwortet genau eine Frage. Der Stil „Karteikarte“ bleibt, nur die Anordnung ändert sich.

## Entschieden (2026-12-27)

Fünf Reiter, neu sortiert. Hochladen ist kein Reiter mehr, sondern ein Knopf, der überall erreichbar ist.

| Reiter | Frage | Inhalt |
|---|---|---|
| Übersicht | Was muss ich tun? | Aufgaben nach Fälligkeit, darunter „neu angekommen“ und „wird gerade gelesen“ |
| Dokumente | Wo ist es? | Liste mit Filtern ([F12](F12-dokumente-finden.md)), Detailseite |
| Prüfen (Zahl) | Wo ist die KI unsicher? | unsichere Angaben ([F06](F06-angaben-speichern.md)) und Trennungen ([F04](F04-stapel-trennen.md)) |
| Kalender | Wann? | Fristen, Termine, Aufgaben ([W02](W02-kalender.md)) |
| Chat | Was steht drin? | Fragen und Suchen ([F10](F10-chat.md)) |
| Zahnrad | Einstellungen | Personen, Kisten, Modell, Scan-Ordner |

## Fertig, wenn

- [ ] Die fünf Reiter stehen in dieser Reihenfolge, auf 375 px Breite ohne Querscrollen.
- [ ] „Hochladen“ ist von jeder Seite mit einem Klick erreichbar, Dateien lassen sich weiter hineinziehen.
- [ ] Alte Adressen (`/hochladen`, `/pruefen`, `/dokumente/4`) funktionieren weiter.
- [ ] Die Zahl am Reiter „Prüfen“ stimmt mit den offenen Einträgen überein und verschwindet bei null.
- [ ] Die Modellwahl steht in den Einstellungen, nicht mehr über dem Chat.
- [ ] Eigenbauten sind durch fertige Bausteine ersetzt: `TypeSelect`, `DatePicker`, `Dropdown`, Knöpfe, Felder, Meldungen.

## Annahmen

- Fertige Bausteine kommen aus **shadcn** (auf Radix), wie in der Lernplattform, eingefärbt im Stil „Karteikarte“.

## Nicht Teil davon

Neue Farben oder Schriften, helles und dunkles Schema zum Umschalten.
