# F14 Personen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant

## Ziel

Jedes Dokument gehört zu einer Person im Haushalt, ohne dass man vorher etwas einrichtet.

## Entschieden (2026-12-27)

Die KI legt Personen selbst an, sobald ein neuer Name als Empfänger auftaucht.

## Ablauf

1. Die Auswertung liest den Empfänger, z. B. „Frau Erika Mustermann“.
2. Gibt es die Person schon, auch in anderer Schreibweise, wird das Dokument zugeordnet. Sonst entsteht sie neu.
3. Unter „Einstellungen → Personen“ kann man umbenennen, zusammenführen und löschen.

## Fertig, wenn

- [ ] „Erika Mustermann“, „Frau E. Mustermann“ und „MUSTERMANN, ERIKA“ ergeben **eine** Person oder eine Rückfrage unter
      „Prüfen“, nie still drei Personen.
- [ ] Zusammenführen verschiebt alle Dokumente, die andere Schreibweise wird gemerkt und künftig richtig zugeordnet.
- [ ] Eine Person mit Dokumenten lässt sich nur löschen, wenn man eine andere als Ersatz wählt oder „ohne Person“ bestätigt.
- [ ] Ein Dokument ohne lesbaren Empfänger steht unter „ohne Angabe“ und unter „Prüfen“.

## Annahmen

- Gleiche Namen werden mit festen Regeln verglichen (Groß/Klein, Anrede, Reihenfolge, Initialen), nicht mit der KI.
  Passt nur die Initiale, wird gefragt: „E. Mustermann“ könnte auch Emil sein.
- Die Person steht auch in Paperless, als eigenes Feld am Dokument. Wie genau, wird vor dem Bauen am API-Schema geprüft.

## Nicht Teil davon

Eigene Anmeldung je Person, Rechte je Person.
