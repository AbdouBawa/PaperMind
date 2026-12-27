# F02 Kiste und Blatt

Freigabe: ja (Nutzer im Chat, 2026-12-27, samt Annahmen)
Stand: gebaut (2026-12-27), im Browser noch nicht angesehen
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
5. Unter „Neues Papier kommt in“ wählt man, welche Kiste gerade gefüllt wird, oder „keine Kiste“.
6. Eine Kiste lässt sich löschen. Liegen Dokumente darin, haben sie danach keinen Ablageort mehr, das sagt die Rückfrage.

## Fertig, wenn

- [x] Zwei Stapel nacheinander zählen lückenlos weiter, auch nach einem Neustart.
- [x] Beidseitig gescannt: Vorder- und Rückseite zählen als **ein** Blatt.
- [x] Der Ablageort steht am Dokument, an der Aufgabe und in den Quellen des Chats.
- [x] Wird eine Trennung korrigiert, stimmen die Blattbereiche danach wieder, ohne dass sich andere Dokumente verschieben.
- [x] Kiste und Blatt lassen sich am Dokument von Hand ändern oder entfernen.
- [x] Eine versehentlich angelegte Kiste lässt sich löschen, danach wird die Kiste davor wieder gefüllt.
- [x] Ohne aktive Kiste läuft alles weiter, das Dokument zeigt „kein Ablageort“.

Durchgespielt mit echtem Paperless und LM Studio: ein beidseitiger Stapel über den Scan-Ordner (vier Seiten, zwei Briefe)
ergab Blatt 1 und Blatt 2, nach einem Neustart zählte der nächste Stapel ab Blatt 3 weiter.

## Annahmen

- Auch Hochgeladenes von der Seite zählt in die aktive Kiste. Gibt es kein Papier dazu, entfernt man den Ablageort am Dokument.
- „Beidseitig“ ist eine Einstellung des Scan-Ordners. Leere Rückseiten gehören nicht zum Dokument, zählen aber für das Blatt.
  Der Scanner darf leere Seiten deshalb nicht selbst weglassen, sonst stimmt die Zählung nicht.
- „Beidseitig“ heißt `SCAN_DUPLEX` in `backend/.env`. Hochgeladenes zählt immer ein Blatt je Seite.
- Was PaperMind nicht annimmt (schon vorhanden, unlesbar), bekommt kein Blatt. Dieses Papier gehört nicht in die Kiste.
- Kommt eine gescheiterte Datei noch einmal, behält sie ihr Blatt. Wer das zuletzt gezählte Blatt von Hand ändert oder
  entfernt, setzt damit auch die Zählung zurück.

## Nicht Teil davon

Etiketten drucken, Barcodes, Papier umsortieren.
