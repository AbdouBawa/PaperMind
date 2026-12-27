# Bekannte Einschränkungen

## Auswertung

- **„Sicher“ ist eine Regel, keine Wahrscheinlichkeit.** Es heißt, dass der Wert wörtlich im gelesenen Text steht. Ein richtiger Wert
  im falschen Feld gilt ebenfalls als sicher, ebenso ein kurzer Betrag, der zufällig als Zahl vorkommt.
- **Nur Dokumente, die über PaperMind ankommen,** werden gelesen und ausgewertet. Was nur in Paperless liegt, erscheint in der Liste
  mit den Angaben von dort. Suche nach Bedeutung und Chat kennen es nicht.
- **Ältere Uploads** werden nicht von selbst nachgelesen. Das geht nur über die API: `POST /api/uploads/{id}/read`.
- **Lange Dokumente** werden bei 36.000 Zeichen gekürzt, die Seite sagt das dann.
- **Sehr viele Beträge oder Fristen** können die Antwort des Modells abschneiden. Die Auswertung meldet dann einen Fehler und lässt sich
  wiederholen.
- **Vorhandener Text im PDF** wird nicht genutzt, jede Seite wird neu gelesen.

## Fristen

- Wochenenden zählen mit, Feiertage nicht.
- Regeln wie „3 Monate vor Vertragsende“ oder „zum Quartalsende“ rechnet PaperMind nicht aus. Sie bleiben ohne Datum.

## Suche und Chat

- Ob es auf eine Frage keine Antwort gibt, entscheidet das Sprachmodell. Falsche Antworten sind möglich, darum die Quellen.
- Steht die Antwort in einer Tabelle, findet der Chat sie oft nicht ([Messung](messungen.md), Abschnitt 7).
- Das Gespräch ist nach dem Neuladen der Seite weg.
- Abhaken erkennt der Chat an festen Wörtern wie „abhaken“, „erledigt“ oder „bezahlt“.
- Die Stichwortsuche gibt es nur mit SQLite.

## Scannen und Papier

- Seiten ohne Briefkopf, z. B. ein Kassenbon, gehen beim Trennen fast immer an den Menschen.
- Wird ein abgelegtes Dokument geteilt oder verbunden, liest die KI neu. Von Hand geänderte Angaben bleiben am alten Dokument, das in
  Paperless mit `[ersetzt]` im Titel stehen bleibt.
- Doppelte Dateien erkennt PaperMind nur bei gleichem Inhalt. Derselbe Brief zweimal gescannt ergibt zwei Dokumente.
- Die Blattzählung stimmt nur, wenn das Papier in Scanreihenfolge in der Kiste liegt. Was als doppelt oder unlesbar aussortiert wurde,
  gehört nicht hinein.
- Mit einem echten Scanner ist der Scan-Ordner noch nicht geprüft.

## Zusammenspiel mit Paperless

- Hat PaperMind eine eigene Angabe zu Typ, Absender oder Datum, zeigt es diese. Eine spätere Änderung direkt in Paperless sieht man
  dort dann nicht.
- Paperless-AI und ähnliche Dienste können Titel und Typ nach dem Import ändern.

## Betrieb

- Ein Passwort für alle, keine Benutzerkonten, kein HTTPS. Nur fürs eigene WLAN, nicht fürs Internet. Am echten Handy noch nicht geprüft.
- Getestet nur mit Python 3.12. Docker Compose ist ungetestet.
- Der [Durchgang von Hand](tests.md) durch alle Seiten, auch bei Handybreite, steht noch aus.
- Eine Datei wird beim Hochladen ganz in den Arbeitsspeicher geladen, bis zur eingestellten Höchstgröße.
- Es gibt nur ein Farbschema.
