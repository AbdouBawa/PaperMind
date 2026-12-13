# Auftrag: Fragen zu einem Dokument schreiben

Du bekommst die Seitenbilder eines einzigen Dokuments (PNG, eine Datei je Seite, `seite_01.png` = Seite 1).
Sieh dir **nur diese Bilder** an. Öffne keine anderen Dateien, suche nichts im Dateisystem und lies keinen Text,
den jemand anderes aus dem Dokument gewonnen hat.

Stell dir vor, der Besitzer des Dokuments will später etwas darin nachschlagen. Schreib die Fragen, die er stellen würde.

## Fragen
Schreib **15 Fragen** auf Deutsch, verteilt über das ganze Dokument (nicht nur die erste Seite):
- 3 `wortnah`: fragt nach einem Fakt und nutzt dabei Wörter, die so auf der Seite stehen.
- 4 `alltag`: so, wie ein Laie fragt, in eigenen Worten, ohne die Fachwörter der Seite
  (z. B. „Wie komme ich aus dem Vertrag raus?“ statt „Kündigungsfrist“).
- 3 `zahl_datum`: Antwort ist ein Betrag, eine Frist, ein Datum oder eine andere Zahl.
- 1 `tabelle`: Antwort steht in einer Tabelle. Gibt es keine Tabelle, stattdessen eine weitere `alltag`-Frage.
- 4 `ohne_antwort`: Die Frage passt zum Dokument und klingt plausibel, die Antwort steht aber **nirgends** darin.
  Prüfe das auf allen Seiten.

Jede Frage mit Antwort muss sich aus **einer Stelle** auf **einer Seite** beantworten lassen. Keine Ja/Nein-Fragen.
Fragen nicht nach Namen oder Adressen von Privatpersonen.

## Ausgabe
Schreib genau eine JSON-Datei an den Pfad, den der Auftrag nennt, und sonst nichts:
```json
{
  "dokument": "<dok>",
  "autor": "<dein Modellname>",
  "datum": "<JJJJ-MM-TT>",
  "fragen": [
    {"id": 1, "art": "alltag", "frage": "…", "antwort": "kurze Antwort", "seite": 3,
     "beleg": "wörtlich vom Bild abgeschriebene Stelle, 5 bis 25 Wörter"}
  ]
}
```
Bei `ohne_antwort`: `"antwort": ""`, `"seite": null`, `"beleg": ""`.
Antworte danach nur mit einer Zeile: Anzahl Fragen je Art.
