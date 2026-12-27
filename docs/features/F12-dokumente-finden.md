# F12 Dokumente finden und sortieren

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: gebaut (2026-12-27), im Browser und mit echtem Paperless noch nicht angesehen
Deckt ab: F12, W01

## Ziel

Ein Dokument ist mit zwei Klicks gefunden: nach Person, Absender, Typ oder Zeitraum.

## Entschieden (2026-12-27)

Sortiert wird nach Dokumenttyp, Person und Datum, von selbst nach der Auswertung ([F06](F06-angaben-speichern.md)).

## Fertig, wenn

- [x] Filter nach Person und Absender zusätzlich zu Typ und Zeitraum, alle miteinander kombinierbar.
- [x] Die Liste lässt sich nach Typ, Person oder Monat gruppieren.
- [x] Filter stehen in der Adresse: „Zurück“ zeigt dieselbe Liste.
- [ ] Auf dem Handy liegen die Filter hinter einem Knopf, aktive Filter bleiben sichtbar.
      Offen: gebaut und das Verhalten getestet, aber noch nicht bei 375 px angesehen.
- [x] Dokumente ohne Person oder Absender sind unter „ohne Angabe“ auffindbar.

## Annahmen

- Standard ist die Liste nach Datum, neueste zuerst. Die Gruppierung merkt sich der Browser.
- Typ, Absender und Datum gelten wie in PaperMind, sonst wie in Paperless ([Entscheidung 33](../entscheidungen.md)).
- Eine unklare Person zählt als „ohne Angabe“, bis unter „Prüfen“ entschieden ist.

## Belegt

`backend/tests/test_documents_find.py` und `DocumentsPage.test.tsx`. Dazu das echte Backend mit einem erfundenen
Paperless-Ersatz (57 Dokumente, 20 davon mit eigenen Angaben): Filter einzeln und zusammen, Gruppen über drei Seiten ohne
doppelte oder fehlende Dokumente. Das Aussehen bei 1280 und 375 px hat noch niemand angesehen.

## Nicht Teil davon

Ordner auf der Festplatte oder in Paperless, eigene Schlagwörter.
