# N04 Zugriff im Heimnetz mit Passwort

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: gebaut (2026-12-27), Prüfung am echten Handy und in Apple Kalender offen
Deckt ab: N04, N07

## Ziel

PaperMind lässt sich am Handy im eigenen WLAN nutzen, ohne dass andere im Netz die Dokumente sehen.

## Entschieden (2026-12-27)

Im Heimnetz erreichbar, geschützt durch ein Passwort.

## Fertig, wenn

- [x] Ohne Anmeldung liefert kein Endpunkt Daten, auch keine Vorschau und keinen Download. Ein Test geht **alle** Endpunkte durch
      (`backend/tests/test_auth.py`).
- [x] Einzige Ausnahme ist der Abo-Link des Kalenders mit seinem Schlüssel ([W02](W02-kalender.md)). Anmelden und
      Anmeldestatus sind notgedrungen auch offen, sie liefern keine Daten.
- [ ] Der Abo-Link funktioniert in Apple Kalender auf einem anderen Gerät im Heimnetz. Offen: Der Link
      liefert die Datei auch ohne Anmeldung (Test), auf einem anderen Gerät ist er noch nicht ausprobiert.
- [x] Nach mehreren falschen Versuchen wird das Anmelden kurz gesperrt (5 Versuche, 60 Sekunden).
- [x] Die Anmeldung bleibt auf dem Gerät bestehen, bis man sich abmeldet oder 30 Tage um sind.
- [x] Ohne gesetztes Passwort startet das Backend nur auf `127.0.0.1`, nie offen im Netz. Das Startskript gibt dann nichts
      frei. Wer `uvicorn` von Hand mit `--host 0.0.0.0` startet, bekommt von anderen Geräten nur 403 (im Test simuliert).
- [ ] Alle Seiten sind auf dem Handy benutzbar, am echten Gerät geprüft. Offen: Das kann nur der Nutzer am Handy.

## Annahmen

- Ein Passwort für alle. Es wird mit einem Befehl gesetzt und nur verschlüsselt (als Hash) gespeichert.
- Im Heimnetz ohne HTTPS: Wer im selben WLAN mitliest, könnte das Passwort sehen. Das steht so in `docs/betrieb.md`.

## Nicht Teil davon

Zugriff aus dem Internet, mehrere Benutzer, Passwort vergessen per Mail.
