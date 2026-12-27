# F04 Stapel in Dokumente trennen

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: gebaut (2026-12-27), am Handy noch nicht angesehen
Deckt ab: F04, F05

## Ziel

Ein Stapel mit vielen Briefen wird als eine Datei gescannt. PaperMind macht daraus einzelne Dokumente.

## Entschieden (2026-12-27)

Die KI trennt selbst. Nur wo sie unsicher ist, sieht der Mensch die Seiten und verschiebt die Trennung.

## Ablauf

1. Alle Seiten werden gelesen.
2. Für jede Seite entscheidet die KI: Beginnt hier ein neues Dokument? Dazu kommen feste Hinweise wie „Seite 2 von 3“,
   ein neuer Briefkopf oder eine leere Seite.
3. Alles sicher: Die Dokumente gehen einzeln weiter in Auswertung und Paperless.
4. Etwas unsicher: Der **ganze Stapel** wartet unter „Prüfen“. Zuerst fragt PaperMind nur: ein
   Dokument oder mehrere? Bei mehreren steht je Dokument ein Kasten mit seinen Seiten, beginnend mit dem Vorschlag der KI.
   Unter jeder Seite steht „Hier beginnt ein neues“ oder „Gehört zum Dokument davor“. (Die erste Fassung mit einem Knopf
   zwischen allen Seiten war dem Nutzer zu unübersichtlich, 2026-12-27.)

## Fertig, wenn

- [x] Ein Teststapel aus mindestens 10 bekannten Dokumenten wird getrennt, das Ergebnis ist gezählt und dokumentiert
      (richtige, fehlende und falsche Trennungen, siehe [messungen.md](../messungen.md), Abschnitt 11).
- [x] Ein mehrseitiger Brief mit „Seite 2 von 3“ bleibt zusammen.
- [x] Unsichere Stellen erscheinen unter „Prüfen“, vorher landet nichts davon in Paperless.
- [ ] Trennen und Zusammenfügen geht mit Maus, Tastatur und auf dem Handy. Maus und Tastatur: Alles sind Knöpfe, mit
      Tests belegt. Offen: Auf dem Handy hat es noch niemand angesehen.
- [x] Auch ein schon abgelegtes Dokument lässt sich nachträglich teilen oder mit dem nächsten verbinden.
- [x] Ungültige Antwort der KI: Der Stapel wartet unter „Prüfen“, er wird nicht blind getrennt.

## Annahmen

- Bei einer nachträglichen Korrektur entstehen neue Dokumente in Paperless. Das alte wird als „ersetzt“ markiert und
  **nicht gelöscht**. Löschen macht der Mensch in Paperless selbst.
- Die Erkennung läuft auch bei Dateien, die auf der Seite hochgeladen werden, sobald sie mehr als eine Seite haben.

## Nicht Teil davon

Seiten innerhalb eines Dokuments umsortieren. Korrekturen als Beispiele für die KI merken (steht im Konzept, kommt als
Vorschlag in [ki-verbesserungen.md](../ki-verbesserungen.md), wenn die Messung den Bedarf zeigt).
