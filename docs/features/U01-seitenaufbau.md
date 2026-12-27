# U01 Seitenaufbau und fertige Bausteine

Freigabe: ja (Nutzer im Chat, 2026-12-27)
Stand: gebaut (2026-12-27), noch nicht vom Nutzer angesehen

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
| Chat | Was steht drin? | Fragen ([F10](F10-chat.md)), die Suche steht seit 2026-12-27 in der Kopfzeile |
| Zahnrad | Einstellungen | Personen, Kisten, Modell, Scan-Ordner |

## Fertig, wenn

- [x] Die fünf Reiter stehen in dieser Reihenfolge, auf 375 px Breite ohne Querscrollen.
- [x] „Hochladen“ ist von jeder Seite mit einem Klick erreichbar, Dateien lassen sich weiter hineinziehen.
- [x] Alte Adressen (`/hochladen`, `/pruefen`, `/dokumente/4`) funktionieren weiter.
- [x] Die Zahl am Reiter „Prüfen“ stimmt mit den offenen Einträgen überein und verschwindet bei null.
- [x] Die Modellwahl steht in den Einstellungen, nicht mehr über dem Chat.
- [x] Eigenbauten sind durch fertige Bausteine ersetzt: `TypeSelect`, `DatePicker`, `Dropdown`, Knöpfe, Felder, Meldungen.

## Noch leer oder vorläufig

- **Kalender** ist nur eine Seite mit Hinweis, bis W02 gebaut ist.
- **Einstellungen** enthalten nur das Modell. Personen, Kisten und Scan-Ordner kommen mit F14, F02 und F01.
- **Zahl an „Prüfen“:** zählt Dokumente mit mindestens einer offenen Angabe. Entscheidungen gelten bis F06 nur bis zum
  Neuladen, danach steht die alte Zahl wieder da.
- **Nicht ausprobiert:** Dokumentliste, Detailseite und Modellwahl mit echten Daten (Paperless und LM Studio waren aus).
  Dort sind nur Fehlerzustände gesehen, die Modellwahl mit nachgestellter Antwort.

## Annahmen

- Fertige Bausteine kommen aus **shadcn** (auf Radix), wie in der Lernplattform, eingefärbt im Stil „Karteikarte“.

## Nicht Teil davon

Neue Farben oder Schriften, helles und dunkles Schema zum Umschalten.
