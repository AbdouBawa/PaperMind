# Tests für später (Meilenstein 3, „wann die KI falsch liegt“)

Gesammelt in der Sitzung vom 2026-12-13. Nichts davon ist für die Abnahme von Meilenstein 2 nötig.

## Extraktion (Typ und Felder)
- **Eigene Dokumente als blinder Satz:** dok1 bis dok5 (`/Users/abdullah/LokaleKI/auswertung/`, Text liegt gelesen vor).
  Lösungsdatei nötig (Typ und 5 bis 8 Felder je Dokument), privat unter `backend/data/privat/`.
  Wichtig, weil die Musterbescheide nicht blind sind (frühere Prompts darauf abgestimmt).
- **Verträge:** bisher kein Testdokument mit Lösung (Gym- und Arbeitsvertrag aus dok4/dok5 nehmen).
- **Typ-Erkennung über alle 12 Typen:** bisher nur Bescheide (4) gemessen. Je Typ 2 bis 3 Dokumente sammeln.
- **Sicherheits-Regel prüfen:** Wie oft ist ein falscher Wert als „sicher“ markiert (Wert steht im Text, aber im falschen
  Feld)? Wie oft ist ein richtiger Wert „unsicher“?
- **Fristen ohne Datum** („Unterlagen nachreichen“) und Fälligkeitstermine aus Zahlungsplänen: bisher verfehlt.
- **Modelle vergleichen** auf denselben Daten: Gemma 4 26B (Standard), qwen3-30b-a3b, qwen3.5-9b.
  Werkzeug: `backend/tools/extraktion/messen.py --modell …`.
- Regeln je Typ im Prompt: erst auf den Mustern bauen, dann auf den eigenen Dokumenten (blind) prüfen.

## Chat
- **Antwortqualität messen:** 72 Fragen aus `LokaleKI/auswertung/fragen/` (53 mit, 19 ohne Antwort) an den Chat.
  Bewerten: richtig, erfunden, „weiß nicht“ zu Recht oder zu Unrecht, Quelle stimmt. Braucht einen Richter (Tokens vorher nennen).
- Gemma gegen qwen3.5-9b im Chat (Zeit und Qualität).

## Suche
- HyDE (Musterantwort vor der Suche) auf ViDoRe messen, ohne Tokens, 30 bis 45 min.
- ViDoRe-Reranker über alle 6 Sprachen (45 bis 60 min).

## Grenzfälle der App
- Sehr lange Dokumente (über 36.000 Zeichen, Text wird gekürzt), leere Scans, gedrehte Fotos, LM Studio aus während des Lesens.
