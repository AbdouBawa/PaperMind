# N04 Zugriff im Heimnetz mit Passwort

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant
Deckt ab: N04, N07

## Ziel

PaperMind lässt sich am Handy im eigenen WLAN nutzen, ohne dass andere im Netz die Dokumente sehen.

## Entschieden (2026-12-27)

Im Heimnetz erreichbar, geschützt durch ein Passwort.

## Fertig, wenn

- [ ] Ohne Anmeldung liefert kein Endpunkt Daten, auch keine Vorschau und keinen Download. Ein Test geht **alle** Endpunkte durch.
- [ ] Einzige Ausnahme ist der Abo-Link des Kalenders mit seinem Schlüssel ([W02](W02-kalender.md)).
- [ ] Der Abo-Link funktioniert in Apple Kalender auf einem anderen Gerät im Heimnetz.
- [ ] Nach mehreren falschen Versuchen wird das Anmelden kurz gesperrt.
- [ ] Die Anmeldung bleibt auf dem Gerät bestehen, bis man sich abmeldet oder 30 Tage um sind.
- [ ] Ohne gesetztes Passwort startet das Backend nur auf `127.0.0.1`, nie offen im Netz.
- [ ] Alle Seiten sind auf dem Handy benutzbar, am echten Gerät geprüft.

## Annahmen

- Ein Passwort für alle. Es wird mit einem Befehl gesetzt und nur verschlüsselt (als Hash) gespeichert.
- Im Heimnetz ohne HTTPS: Wer im selben WLAN mitliest, könnte das Passwort sehen. Das steht so im README.

## Nicht Teil davon

Zugriff aus dem Internet, mehrere Benutzer, Passwort vergessen per Mail.
