# Gestaltung

## Richtung

PaperMind soll wie ein Aktenwerkzeug wirken: ruhig, sachlich, dicht genug zum Arbeiten.
Die Flächen sind ein warmes Graphit statt Blauschwarz, getrennt durch feine Linien statt
Schatten und Karten. Es gibt genau eine Akzentfarbe, ein gedämpftes Tintenblau, das nur
für die Hauptaktion, den aktiven Menüpunkt, Links und den Fokusrahmen steht. Rot, Ocker
und Grün sind für Bedeutung reserviert (Fristen, Ampel, Status) und tauchen sonst nirgends auf.

## Farben

Alle Farben sind CSS-Variablen in `frontend/src/index.css` (`--pm-*`). Die Standardpalette
von Tailwind ist abgeschaltet, es gibt nur diese Werte.

| Rolle | Variable | Dunkel |
|---|---|---|
| Hintergrund | `--pm-bg` | `#141412` |
| Fläche (Seitenleiste, Felder) | `--pm-surface` | `#1a1a17` |
| Angehoben (Hover, Auswahl) | `--pm-raised` | `#22221f` |
| Linie / starke Linie | `--pm-line`, `--pm-line-strong` | `#2d2d29`, `#46463f` |
| Text / gedämpft / blass | `--pm-text`, `--pm-muted`, `--pm-faint` | `#ecebe4`, `#a8a79d`, `#8a897f` |
| Akzent | `--pm-accent` | `#8fb3e6` |
| Überfällig / fehlt | `--pm-danger` | `#e08e80` |
| Diese Woche / unsicher | `--pm-warn` | `#d8b466` |
| Fertig / sicher | `--pm-ok` | `#8fbf98` |

Ein helles Schema ist als zweiter Variablensatz vorbereitet (`data-theme="light"` am
`<html>`-Element). Einen Umschalter in der Oberfläche gibt es noch nicht.

## Schrift

- **IBM Plex Sans** (400, 500, 600) für Text und Überschriften.
- **IBM Plex Mono** für alles, was man vergleicht: Daten, Zahlen, Dateigrößen, Dateinamen
  und die kleinen Spaltenbeschriftungen in Versalien. Ziffern stehen in gleicher Breite.
- Beide Schriften liegen über `@fontsource` lokal im Projekt (SIL Open Font License).
  Es wird nichts von fremden Servern geladen.
- Grundgröße 15 px. Seitentitel 26 px, Abschnitt 16 px, Hilfstext 13 px.

## Raster und Formen

- Seitenleiste 240 px, Inhalt höchstens 72 rem breit, 40 px Rand.
- Abstände in Schritten von 4 px. Listen und Tabellen sind durch Linien gegliedert.
- Ecken 2 bis 4 px. Keine Schatten, keine Verläufe, keine Glaseffekte.
- Symbole durchgehend aus Lucide, Strichstärke 1,75.
- Bewegung sparsam: kurzes Einblenden der Typ-Auswahl, Fortschrittsbalken. Wer im System
  „Bewegung reduzieren“ eingestellt hat, bekommt keine Animationen.

## Bedienbarkeit

- Sichtbarer Fokusrahmen in der Akzentfarbe auf allen bedienbaren Elementen, Sprunglink
  „Zum Inhalt springen“.
- Status nie nur als Farbe: Ampel und Importstatus haben immer Text oder Textalternative.
- Unter 768 px wird die Seitenleiste zur Leiste am unteren Rand, Tabellen werden zu Listen.
- Jede Seite hat einen Lade-, einen Leer- und einen Fehlerzustand (`components/states.tsx`).
