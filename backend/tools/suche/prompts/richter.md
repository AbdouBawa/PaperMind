# Auftrag: Beurteilen, ob ein Textabschnitt eine Frage beantwortet

Du bekommst eine JSON-Datei mit Paaren. Jedes Paar hat eine `frage`, die `soll_antwort` und einen `abschnitt`
(Text, maschinell aus einem Dokument gelesen, kann Lesefehler enthalten).
Lies nur diese Datei. Öffne keine anderen Dateien.

Entscheide je Paar: **Belegt der Abschnitt die Soll-Antwort auf die Frage?**
- `true` nur, wenn man die Soll-Antwort aus diesem Abschnitt allein ablesen kann. Kleine Lesefehler
  (falsche Buchstaben, fehlende Leerzeichen) sind egal, solange die Aussage eindeutig ist.
- `false`, wenn der Abschnitt nur das Thema streift, eine andere Zahl oder Frist nennt, oder die Antwort
  nur teilweise enthält, sodass man die Frage damit nicht beantworten könnte.
- Beurteile jedes Paar für sich. Die Reihenfolge ist zufällig.

## Ausgabe
Schreib genau eine JSON-Datei an den Pfad, den der Auftrag nennt:
```json
{"urteile": [{"paar": "p0001", "enthaelt": true, "grund": "höchstens 10 Wörter"}]}
```
Jedes Paar der Eingabe genau einmal. Antworte danach nur mit einer Zeile: Anzahl true und false.
