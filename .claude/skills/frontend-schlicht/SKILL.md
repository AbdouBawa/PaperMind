---
name: frontend-schlicht
description: Oberfläche von PaperMind im gewählten Stil „Karteikarte“ gestalten oder umgestalten. Nutzen bei Aufträgen zu Aussehen, Layout, Farben, Schrift, Abständen, Redesign einer Seite oder beim Bau einer neuen Seite.
---

# Oberfläche im Stil „Karteikarte“

Die Richtung ist entschieden (2026-11-22, Plan in `PLAN-Redesign.md`, Vorlage
`docs/entwurf/karteikarte-hochladen.html`). Nicht erneut nach Richtung, Farben oder Schrift fragen.
Ein Redesign ändert Aussehen und Aufbau, nicht das Verhalten: Funktionen, Fehlermeldungen
und Tastaturbedienung bleiben. `docs/design.md` beschreibt den Stand nach dem Redesign.

## Ablauf

1. **Baseline:** pytest, vitest, typecheck, build grün, bevor etwas geändert wird.
2. **Seite für Seite.** Bei einer Seite: umbauen, Screenshots in 1280 und 375 px ansehen, Selbstprüfung,
   typecheck, test, build. Bei Änderungen am Fundament oder an der ersten Seite vor weiteren Seiten zeigen.
3. Am Ende `docs/design.md` und README anpassen. Commit erst nach Zustimmung.

Screenshots: im Projekt ist kein Playwright. Playwright mit Chromium in einem Ordner außerhalb des
Projekts (Scratchpad) installieren, Backend und Oberfläche über `.claude/launch.json` starten.
Das Handybild im echten Ausschnitt aufnehmen (nicht ganze Seite), sonst überlagert die untere Leiste den Inhalt.
Zustände wie „Fertig“ oder „Fehlgeschlagen“ lassen sich per Playwright-`route` simulieren, ohne in Paperless etwas anzulegen.

## Werte (Quelle: `frontend/src/index.css`, hier nur zur Orientierung)

- **Grund** `#10201A` mit feiner heller Diagonalfaser nur auf dem Grund. **Karte** je Seite eine Farbe
  (`.tone-*`), Radius 14, Schatten, Innenabstand 50 (Handy 20), darin die **Naht** (gestrichelt, Ton in Ton).
- **Reiter** oben (Handy: Leiste unten), je Seite eine Farbe, aktiver Reiter höher und fett:
  Übersicht Himmel, Dokumente Sand, Prüfen Rosé, Kalender Mint, Chat Flieder. Unterseiten gehören zu ihrem Reiter,
  Seiten ohne Reiter (Hochladen, Einstellungen, 404) bekommen Mint. Zuordnung nur in `Layout.tsx`.
- **Schrift:** Überschriften Lora 500, alles andere Figtree. Grundschrift 16 px, Meta nie unter 12 px.
- **Knöpfe:** Hauptknopf dunkelgrün gefüllt (`accent`), Höhe 44. Felder halbtransparent weiß, Rand `line-strong`.
- **Status auf der Karte:** nur `ok`, `warn`, `danger` (dunkle Werte), immer mit Text oder Symbol.
  Auf dem dunklen Grund (Kopfzeile) nur `onbg-*`.

## Regeln

- Keine Hex-Farben in Seiten, nur Variablen und Tailwind-Namen aus `index.css`. Wiederholt sich ein
  Muster zum dritten Mal, wird es ein Baustein in `components/ui/`. Knöpfe, Felder, Auswahl, Meldungen kommen aus den
  shadcn-Bausteinen dort, nicht von Hand (siehe `docs/design.md`, Abschnitt U01). Nicht anfassen: `api.ts`, `queries.ts`, `hooks/`, `lib/`, Backend.
- Tailwind verwirft unbekannte Klassen stumm. Nach dem Entfernen oder Umbenennen eines Tokens mit
  `/usr/bin/grep` suchen, ein grüner Build beweist nichts.
- Nicht verwenden: Schraffur auf der Karte, kräftige Naht, GROSSBUCHSTABEN-Beschriftungen, Verläufe,
  Glaseffekte, Emoji. Pro Seite höchstens drei Schriftgrößen und zwei Stärken.
- Eine Hauptaktion je Seite (einziger gefüllter Knopf). Erklärtext nur, wo ohne ihn etwas unklar wäre.
- Verhalten bleibt: Lade-, Leer- und Fehlerzustand, sichtbarer Fokusrahmen, Tippflächen am Handy ab 44 px,
  unter 768 px Leiste unten und Listen statt Tabellen, kein seitliches Scrollen.
- Texte: aktive Verben („Dateien auswählen“), Fehlermeldungen nennen die Lösung.

## Kontrast mit Werkzeug prüfen

Nicht nach Augenmaß. Ein kleines Node-Skript mit der WCAG-Formel (Scratchpad) rechnet alle Paare:
Text, gedämpft, schwach und die drei Statusfarben auf **allen fünf** Kartenfarben und auf den halbtransparenten
Flächen, Feldrand und Fokusrahmen (je 3:1), Reitertext, Knopftext, Schrift auf dem Grund (4,5:1).
Neue Farben erst nach diesem Lauf übernehmen. Deaktivierte Elemente sind ausgenommen.

## Selbstprüfung am Screenshot

Ist in zwei Sekunden klar, was die Seite ist und was die Hauptaktion? Was lässt sich weglassen, ohne dass eine
Funktion fehlt? Sind Größen, Farben und Rahmen mehr als nötig (Hick: wenige Optionen)? Fluchten die Kanten?
Ist auf dem Handy etwas abgeschnitten oder zu klein (Fitts: Ziele ab 44 px)? Sieht es nach Vorlage aus
(gleichförmige Karten, Floskeln)? Dann nachbessern.

## Abschluss

`npm --prefix frontend run typecheck`, `npm --prefix frontend test`, `npm --prefix frontend run build`.
Tests, die an CSS-Klassen hängen (`tasks.test.tsx`, `review.test.tsx`), dürfen an neue Klassen
angepasst werden, die geprüfte Bedeutung bleibt. Kurz berichten: umgestellte Seiten, Screenshots,
Kontrasttabelle, was nicht geprüft ist.
