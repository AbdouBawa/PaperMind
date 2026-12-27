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
- Bewegung ruhig und kurz (150 bis 300 ms, Dauern als Variablen `--pm-dur-*` in `index.css`).
  Es bewegen sich nur Deckkraft, Farbe und eine Verschiebung bis 6 px, nichts hüpft, nichts läuft
  dauernd (Ausnahme: das Drehsymbol bei „wird verarbeitet“ und beim Laden).
  - Reiterwechsel: Reiterhöhe und Kartenfarbe wechseln weich. Die Breite der fetten Schrift ist
    reserviert, damit die Nachbarreiter nicht springen.
  - Seitenwechsel: View Transition (`viewTransition` an Link und NavLink, Router in `App.tsx` als
    `createBrowserRouter`), ein schlichtes Überblenden der Seite in 200 ms. Browser ohne
    View Transitions wechseln ohne Animation.
  - Listen (Dokumente, Aufgaben, letzte Uploads, Chat-Beispiele) blenden nur beim ersten Aufbau
    gestaffelt ein (`.stagger-in`, höchstens acht Stufen à 30 ms), nicht beim Blättern oder Filtern.
  - Statuswechsel (Importstatus, Fälligkeitsfarbe, Abhaken) wechseln die Farbe in 150 ms.
  - Die Karte blendet beim ersten Laden ein, der Ladehinweis erst nach 120 ms (kein Flackern).
  - „Bewegung reduzieren“ im System: alle Animationen und Übergänge auf Null, Verzögerungen
    entfallen, die View Transition wird abgeschaltet. Nichts bleibt unsichtbar.

## Bedienbarkeit

- Sichtbarer Fokusrahmen in der Akzentfarbe auf allen bedienbaren Elementen, Sprunglink
  „Zum Inhalt springen“.
- Status nie nur als Farbe: Ampel und Importstatus haben immer Text oder Textalternative.
- Unter 768 px wird die Seitenleiste zur Leiste am unteren Rand, Tabellen werden zu Listen.
- Jede Seite hat einen Lade-, einen Leer- und einen Fehlerzustand (`components/ui/states.tsx`).

## Chat und Suche (Meilenstein 2, 2026-12-13)

- Chat-Seite (Reiter Chat, Flieder) nur zum Fragen. Gesucht wird seit 2026-12-27 in der Kopfzeile, auf jeder Seite: vorher
  gab es zwei Suchen, unter Dokumente und im Chat. Das Feld über der Dokumentliste grenzt nur diese Liste ein. Die Handy-Leiste bleibt bei fünf Reitern.
- Antwort als Fließtext, darunter „Quellen“ (genannte Abschnitte `[n]` mit Dokument, Seite, Ausschnitt in drei Zeilen),
  weitere gefundene Stellen eingeklappt. Status nur als Text mit Symbol.
- Upload-Zeile: zweite Statuszeile „Wird gelesen / Durchsuchbar / Nicht durchsuchbar“ in `warn`, `ok`, `danger`.
- Noch nicht im Browser bei 1280 und 375 px angesehen.

## Prüfen mit echten Daten (Meilenstein 2, 2026-12-14)

- Die Prüfen-Seite zeigt echte KI-Auswertungen (`GET /api/review`), links das Original aus Paperless (immer als `iframe`,
  weil Paperless auch Bilder als Archiv-PDF ausliefert), rechts die Felder nach Ampel sortiert. Hinweis oben: Entscheidungen
  werden **nicht gespeichert** und ändern nichts in Paperless.
- Der Dokumenttyp wird mit derselben Auswahl wie beim Hochladen geändert (12 feste Typen), alle anderen Felder als Text.
- „x % sicher“ ist eine feste Regel (siehe `docs/api.md`), keine Wahrscheinlichkeit.
- Läuft noch etwas, steht oben „1 Dokument wird noch gelesen oder ausgewertet …“, neue Einträge kommen von selbst; die
  Ansicht bleibt beim geöffneten Dokument.
- Upload-Zeile: dritte Statuszeile „Wird ausgewertet (Typ, Beträge, Fristen) … / Ausgewertet · auf der Prüfen-Seite ansehen /
  Nicht ausgewertet“. Nach 15 Minuten ohne Änderung hört die Seite auf nachzufragen und sagt das.
- Detailansicht: „Im Chat befragen“ führt zur Chat-Seite, beschränkt auf dieses Dokument. Dort steht es oben im Rahmen, mit
  „Alle Dokumente fragen“ zum Aufheben (F10).
- Nur teilweise im Browser angesehen (Screenshots des Nutzers bei Desktop-Breite). 375 px nicht geprüft.

## Seitenaufbau und Bausteine (U01, 2026-12-27)

- Reiter: Übersicht (Himmel), Dokumente (Sand), Prüfen (Rosé, mit Zahl), Kalender (Mint), Chat (Flieder). Seiten ohne
  Reiter (Hochladen, Einstellungen, Suche, 404) bekommen Mint.
- „Hochladen“ und das Zahnrad stehen im Kopf auf dem dunklen Grund, deshalb ohne eigenen Knopf auf den Seiten. Am Handy
  stehen Suche und Verbindungsstatus in eigenen Zeilen darunter.
- Übersicht: zuerst Aufgaben, dann „Wird gerade gelesen“ (nur wenn etwas läuft) und „Neu angekommen“, zuletzt die Kennzahlen.
- Knöpfe, Felder, Auswahllisten, Kalenderfeld, Kästchen, Meldungen und Umschalter kommen aus shadcn (Radix), eingefärbt
  mit den Namen aus `index.css`. shadcn-Namen bedeuten bei uns anderes: `muted` ist eine Textfarbe, `accent` das Dunkelgrün
  der Hauptknöpfe. Neue Bausteine deshalb mit `npx shadcn view <name>` ansehen und die Klassen umschreiben, kein `shadcn init`.
- Dokumente (F12): Am Handy liegen Filter, Sortierung und Gruppierung in einem Dialog hinter „Filter“, gesetzte Filter
  stehen als Marken zum Entfernen darunter. Gruppen haben eine Überschrift mit Anzahl, auf der nächsten Seite mit
  „(Fortsetzung)“. Noch nicht im Browser angesehen.
- Im Browser angesehen bei 1280 und 375 px, ohne seitliches Scrollen. Dokumente, Detailseite und Modellwahl nur ohne
  echte Daten.
