# W05 Briefe an mehrere Personen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: gebaut (2026-12-27), im Browser und mit echten Briefen noch nicht angesehen
Baut auf: [F14 Personen](F14-personen.md)

## Ziel

Ein Brief an mehrere Personen („Erika und Max Mustermann“, „Familie Mustermann“) gehört allen, die gemeint sind, und steht
bei jeder von ihnen.

## Wie es vorher war

Ein Dokument konnte genau einer Person gehören. Bei „Erika und Max Mustermann“ fragte PaperMind unter „Prüfen“ ohne Vorschlag,
bei „Familie Mustermann“ mit ähnlichen Namen, wählen konnte man immer nur einen.

## Ablauf (Vorschlag)

1. Stehen die Namen ausgeschrieben da („Erika und Max Mustermann“), ordnet PaperMind das Dokument allen von selbst zu.
   Fehlt bei einem Namen der Nachname, gilt der gemeinsame. Neue Personen entstehen wie bei F14.
2. Bei „Familie Mustermann“ fragt PaperMind unter „Prüfen“: „Wem gehört das Dokument?“ mit Mehrfachauswahl. Alle mit diesem
   Nachnamen sind vorausgewählt. Die Antwort merkt es sich, der nächste Brief an „Familie Mustermann“ fragt nicht mehr.
3. Am Dokument stehen alle Personen und lassen sich einzeln entfernen oder ergänzen.
4. Filter, Gruppen und die Zahl in den Einstellungen zählen das Dokument bei jeder Person.

## Fertig, wenn

- [x] „Erika und Max Mustermann“ ergibt zwei Personen, das Dokument steht in der Liste von beiden, aber nur einmal in „Alle“.
- [x] „Familie Mustermann“ fragt beim ersten Mal, beim zweiten Mal nicht mehr.
- [x] Eine Initiale („E. und M. Mustermann“) führt zur Rückfrage, nie zu einer geratenen Person.
- [x] Zusammenführen und Löschen einer Person funktionieren auch bei gemeinsamen Dokumenten.
- [x] Vorhandene Zuordnungen bleiben nach der Datenbank-Umstellung erhalten.

## Annahmen

- Gemeint ist der Empfänger. Namen, die nur im Text vorkommen (z. B. das Kind in einem Schulbrief), ordnen nichts zu.
- In Paperless stehen alle Namen im vorhandenen Feld, durch Komma getrennt.
- Eine Aufgabe aus so einem Brief entsteht einmal, nicht je Person.

## Wann gefragt wird

| Empfänger | Was passiert |
|---|---|
| „Erika und Max Mustermann“, „Eheleute Erika & Max Mustermann“, „Herrn Max und Frau Erika Mustermann“, „Herr Max Mustermann und Frau Erika Beispiel“ | allen zugeordnet, neue Personen entstehen |
| „Familie Mustermann“, „Eheleute Mustermann“, „Max Mustermann und Familie“ | einmal gefragt, dann für diese Schreibweise gemerkt |
| „Erika Beispiel und Max Mustermann“, „Mustermann, Erika und Max“, „Erika, Max und Lena Mustermann“ | gefragt, solange nicht alle bekannt sind: „Beispiel“ könnte ein zweiter Vorname sein, „Mustermann, Erika“ eine Aufzählung |
| „Swantje und Ole Petersen“, „Erika und Max Stahl“ | ebenso: seltener Vorname oder ein Nachname, der auch ein Gewerbe ist. „Meier und Schulze Bau“ sieht genauso aus |
| „Frau Swantje und Herrn Ole Petersen“, „Herr Martin und Frau Erika Beispiel“ | jedes Mal gefragt: „Swantje“ und „Martin“ könnten Nachnamen sein |
| „E. und M. Mustermann“, „Frau U. Mustermann“ | jedes Mal gefragt |
| „Müller & Co. KG“, „Schmidt und Partner“ | gefragt, es entsteht keine Person |

- Ist auch nur ein Name unklar, wird niemand zugeordnet und niemand angelegt.
- Eine spätere Korrektur am Dokument ändert die gemerkte Antwort nicht. Löscht man eine Person daraus, wird neu gefragt.
- Ohne Anrede entstehen neue Personen nur, wenn der Vorname in einer Liste verbreiteter Vornamen steht
  (`backend/app/features/persons/first_names.py`). Fehlt er, wird gefragt. So wird aus „Meier und Schulze Bau“ niemand.
- „u.“ heißt nur klein geschrieben „und“. „U.“ ist eine Initiale.

## Belegt

Nur durch Tests mit erfundenen Namen: `backend/tests/test_persons_several.py`, `test_documents_find.py`, `test_records.py`,
`test_chat_conversation.py`, `test_migrationen.py` (gefüllte alte Datenbank) und `persons.test.tsx`. **Nicht belegt:** ob das Modell bei echten
Briefen alle Namen so liefert, wie sie im Adressfeld stehen (schreibt es sie um, wird gefragt, [ki-verbesserungen.md](../ki-verbesserungen.md)), und das Aussehen im Browser.

## Nicht Teil davon

Eine eigene „Familie“ als Gruppe, Rechte je Person.
