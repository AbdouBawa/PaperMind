# W06 Eigene Dokumenttypen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant

## Ziel

Passt keiner der zwölf Typen, geht das nicht unter: PaperMind sammelt die fehlenden Typen in einer Liste. Der Mensch macht
daraus später einen richtigen Typ mit eigenen Feldern.

## Wunsch des Nutzers (2026-12-27)

Ein Dokumenttyp, den es noch nicht gibt, wird aufgelistet und lässt sich irgendwann als Typ mit eigenen Feldern einfügen.

## Wie es heute ist

Die zwölf Typen stehen fest im Code. Was nicht passt, wird „Sonstiges“. Eigene Felder haben nur drei Gruppen (Rechnung,
Bescheid, Vertrag).

## Ablauf (Vorschlag)

1. Ein fehlender Typ kommt auf zwei Wegen in die Liste:
   - Der Mensch wählt am Dokument oder beim Hochladen „Anderer Typ …“ und tippt den Namen ein, z. B. „Schulbrief“.
   - Entscheidet sich die KI für „Sonstiges“, nennt sie zusätzlich einen passenden Namen.
2. Das Dokument bleibt vorerst „Sonstiges“, mit dem Hinweis „vorgeschlagen: Schulbrief“.
3. Unter „Einstellungen → Dokumenttypen“ steht: „Schulbrief, 3 Dokumente“ mit „Als Typ anlegen“ und „Verwerfen“.
4. Beim Anlegen vergibt man Namen und Felder: je Feld eine Bezeichnung, die Art (Text, Datum, Betrag) und auf Wunsch einen Hinweis
   für die KI, z. B. „Klasse, wie im Text“.
5. Die gesammelten Dokumente bekommen den neuen Typ und werden neu ausgewertet, damit die Felder gefüllt sind.

## Fertig, wenn

- [ ] „Anderer Typ …“ und der Vorschlag der KI landen in derselben Liste, „Schulbrief“ und „schulbrief“ nur einmal.
- [ ] Ein angelegter Typ steht in jeder Auswahl, im Filter und in der Auswertung, ohne Neustart.
- [ ] Die eigenen Felder stehen am Dokument, unter „Prüfen“ und lassen sich wie alle anderen ändern.
- [ ] Ist LM Studio aus, wird die neue Auswertung nachgeholt.
- [ ] Von Hand geänderte Angaben bleiben bei der neuen Auswertung erhalten.
- [ ] Ein eigener Typ lässt sich umbenennen und löschen, seine Dokumente werden dann „Sonstiges“.

## Annahmen

- Die zwölf vorhandenen Typen und ihre Felder bleiben fest.
- Ein angelegter Typ entsteht auch in Paperless, Vorschläge nicht. In Paperless wird beim Löschen nichts gelöscht.
- Die KI bekommt mehr Typen zur Auswahl. Danach wird auf den Testdokumenten gemessen, ob sie die alten Typen noch so gut trifft.

## Nicht Teil davon

Felder der zwölf festen Typen ändern, Typen automatisch ohne den Menschen anlegen.
