# W05 Briefe an mehrere Personen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant
Baut auf: [F14 Personen](F14-personen.md)

## Ziel

Ein Brief an mehrere Personen („Erika und Max Mustermann“, „Familie Mustermann“) gehört allen, die gemeint sind, und steht
bei jeder von ihnen.

## Wie es heute ist

Ein Dokument kann genau einer Person gehören. Bei „Erika und Max Mustermann“ fragt PaperMind unter „Prüfen“, macht aber keinen
Vorschlag, und man kann nur eine Person wählen. Bei „Familie Mustermann“ schlägt es ähnliche Namen vor, auch davon nur einen.

## Ablauf (Vorschlag)

1. Stehen die Namen ausgeschrieben da („Erika und Max Mustermann“), ordnet PaperMind das Dokument allen von selbst zu.
   Fehlt bei einem Namen der Nachname, gilt der gemeinsame. Neue Personen entstehen wie bei F14.
2. Bei „Familie Mustermann“ fragt PaperMind unter „Prüfen“: „Wem gehört das Dokument?“ mit Mehrfachauswahl. Alle mit diesem
   Nachnamen sind vorausgewählt. Die Antwort merkt es sich, der nächste Brief an „Familie Mustermann“ fragt nicht mehr.
3. Am Dokument stehen alle Personen und lassen sich einzeln entfernen oder ergänzen.
4. Filter, Gruppen und die Zahl in den Einstellungen zählen das Dokument bei jeder Person.

## Fertig, wenn

- [ ] „Erika und Max Mustermann“ ergibt zwei Personen, das Dokument steht in der Liste von beiden, aber nur einmal in „Alle“.
- [ ] „Familie Mustermann“ fragt beim ersten Mal, beim zweiten Mal nicht mehr.
- [ ] Eine Initiale („E. und M. Mustermann“) führt zur Rückfrage, nie zu einer geratenen Person.
- [ ] Zusammenführen und Löschen einer Person funktionieren auch bei gemeinsamen Dokumenten.
- [ ] Vorhandene Zuordnungen bleiben nach der Datenbank-Umstellung erhalten.

## Annahmen

- Gemeint ist der Empfänger. Namen, die nur im Text vorkommen (z. B. das Kind in einem Schulbrief), ordnen nichts zu.
- In Paperless stehen alle Namen im vorhandenen Feld, durch Komma getrennt.
- Eine Aufgabe aus so einem Brief entsteht einmal, nicht je Person.

## Nicht Teil davon

Eine eigene „Familie“ als Gruppe, Rechte je Person.
