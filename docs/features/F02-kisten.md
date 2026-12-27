# F02 Kiste und Blatt

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: geplant
Deckt ab: F02, Teil von F11

## Ziel

Das Papier kommt unsortiert in eine nummerierte Kiste. Die App weiß trotzdem, wo jedes Original liegt: „Kiste 2, Blatt 47–49“.

## Entschieden (2026-12-27)

Automatisch: Eine Kiste ist gerade aktiv, die App zählt die Blätter von selbst weiter.

## Ablauf

1. In den Einstellungen eine Kiste anlegen, sie ist dann aktiv.
2. Stapel scannen und in derselben Reihenfolge in die Kiste legen.
3. Jedes Dokument bekommt Kiste und Blattbereich aus der Scanreihenfolge.
4. Ist die Kiste voll: „Neue Kiste“ anklicken, die Zählung beginnt dort bei 1.

## Fertig, wenn

- [ ] Zwei Stapel nacheinander zählen lückenlos weiter, auch nach einem Neustart.
- [ ] Beidseitig gescannt: Vorder- und Rückseite zählen als **ein** Blatt.
- [ ] Der Ablageort steht am Dokument, an der Aufgabe und in den Quellen des Chats.
- [ ] Wird eine Trennung korrigiert, stimmen die Blattbereiche danach wieder, ohne dass sich andere Dokumente verschieben.
- [ ] Kiste und Blatt lassen sich am Dokument von Hand ändern oder entfernen.
- [ ] Ohne aktive Kiste läuft alles weiter, das Dokument zeigt „kein Ablageort“.

## Annahmen

- Auch Hochgeladenes von der Seite zählt in die aktive Kiste. Gibt es kein Papier dazu, entfernt man den Ablageort am Dokument.
- „Beidseitig“ ist eine Einstellung des Scan-Ordners. Leere Rückseiten gehören nicht zum Dokument, zählen aber für das Blatt.
  Der Scanner darf leere Seiten deshalb nicht selbst weglassen, sonst stimmt die Zählung nicht.

## Nicht Teil davon

Etiketten drucken, Barcodes, Papier umsortieren.
