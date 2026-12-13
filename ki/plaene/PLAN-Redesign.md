# Plan: Frontend-Redesign (schlicht, HCI-gerecht)

Für spätere Sitzungen (auch Sonnet). Erst `AGENTS.md` und `.claude/skills/frontend-schlicht/SKILL.md` lesen.
Jede Phase endet an einem **Gate**: erst weitermachen, wenn der Nutzer zugestimmt hat.

## Geprüfte Quellen (Originaldateien, Stand 2026-11-22)

| Quelle | Befund | Entscheidung |
|---|---|---|
| Anthropic `frontend-design` (anthropics/skills, Datei gelesen) | Will „distinctive“, aber: „the brief's own words always win“, nennt GROSSBUCHSTABEN-Labels, Karten-Einheitsbrei, Verläufe als Standard-Tells, verlangt Zurückhaltung („remove one accessory“), Screenshots zur Selbstkritik, Microcopy-Regeln (aktive Verben, Fehler nennen die Lösung). Lizenz im Repo nicht eindeutig. | **Regeln übernehmen** (Anti-Tells, Microcopy), Skill **nicht installieren** (Gegenzug zu „ruhig“). |
| ~~Vercel web-interface-guidelines~~ | Vom Nutzer ausgeschlossen (Herstellerbias). Nicht verwenden. | **Verworfen.** |
| W3C WCAG 2.2 (WAI) | Neutraler Standard: Kontrast 4,5:1 Text, 3:1 Fokus und Bedienelemente, Zielgröße mind. 24 px (Level AA). Quick-Reference-Text vor Übernahme im Original prüfen, Sekundärquellen widersprechen sich bei Focus Appearance. | **Prüfgrundlage** für den neuen Skill `ui-pruefen` (unter 80 Zeilen, mit Quellenangabe). |
| Material Design Dark Theme (Google) | Dunkelgrau (z. B. #121212) statt Schwarz, höhere Ebenen heller statt Schatten, Text auf Flächen ≥ 4,5:1. | **Grundlage für das dunkle Theme.** |
| Linear-Blog „How we redesigned the Linear UI“ (Originalquelle) | Theme aus drei Eingaben: Basisfarbe, Akzent, Kontrast; LCH-Farbraum. Konkrete Werte nur aus Drittquelle, unbestätigt. | **Vorbild-Prinzip:** wenige Variablen (Basis, Akzent, Kontrast) in `index.css`. |
| Impeccable (pbakaus, Apache-2.0) | Viele Befehle (`critique`, `distill`, `quieter`, `audit`), schreibt bei `init` PRODUCT.md/DESIGN.md (Konflikt mit `docs/design.md`), viel Tokenverbrauch. | **Nicht installieren.** Ideen `distill` (Weglassen) und `quieter` als Fragen in die Selbstprüfung. Optional später einzelne Referenzdateien lesen. |
| Nielsen (Ästhetik und Minimalismus, Fehlermeldungen), Hick, Fitts | Prinzipien, kein Paket. | Als Prüffragen in `frontend-schlicht` (eine Hauptaktion, wenige Optionen, Ziele ≥ 44 px, Fehler nennen die Lösung). |

## Phasen

0. **Ausgangslage:** Commit des KI-Setups klären (Nutzer fragen). Baseline: `pytest backend/tests -q`, `npm --prefix frontend test`, `typecheck`, `build` alle grün.
1. **Skills schärfen:** `frontend-schlicht` um Anti-Tells, Microcopy und Hick/Fitts/Nielsen-Fragen ergänzen, `ui-pruefen` neu. Diff zeigen. **Gate.**
2. **Richtung ist entschieden (2026-11-22):** „Karteikarte“, Entwurf `docs/entwurf/karteikarte-hochladen.html` (Details unten). Der Nutzer hat ihn freigegeben. Gate erledigt.
3. **Fundament:** Variablen in `index.css`, Schrift in `main.tsx`, `ui.tsx`, `states.tsx`, `Layout.tsx`. Dann Entwurf **Layout + Hochladen**, Screenshots 1280 und 375 px, Selbstprüfung, `ui-pruefen`. **Gate.**
4. **Ausrollen**, je Seite: Dokumente, Detail, Dashboard, Prüfen, Chat, 404. Pro Seite Screenshots, `ui-pruefen`, typecheck/test/build, Commit erst nach Zustimmung.
5. **Abschluss:** `docs/design.md` neu, README anpassen, Agent `reviewer` laufen lassen.
6. **Getrennt vom Redesign (eigener Auftrag):** ESLint einführen oder tote `eslint-disable`-Kommentare entfernen, `UploadPage.tsx` zerlegen (berührt `hooks/`, daher nicht im Redesign).

## Gewählter Entwurf „Karteikarte“ (vom Nutzer freigegeben)

Vorlage: `docs/entwurf/karteikarte-hochladen.html` (Seite Hochladen, Desktop). Das Dateiformat ist ein
Entwurfsformat (`<x-dc>`), nur die Werte und die Struktur übernehmen, nicht die Syntax.

- **Idee:** Dunkler Grund, darauf eine helle Karte, Reiter oben wie bei Karteikarten. Jeder Reiter hat eine eigene Farbe.
- **Grund:** `#10201A`, darauf feine helle Diagonalfaser: `repeating-linear-gradient(45deg, rgba(207,227,198,0.07) 0, … 1px, transparent 1px, transparent 5px)`. Die Faser steht nur auf dem Grund, **nicht** auf der Karte.
- **Karte:** `#C5D8BF`, Radius 14, Schatten `0 14px 30px rgba(25,40,20,0.38)`, Innenabstand 50. Darin eine **Naht**: gestrichelt 1,5 px, 9 px vom Rand, Radius 8, `rgba(20,35,26,0.2)` (Ton in Ton, nicht stärker, sonst wirkt sie aufgesetzt).
- **Reiter:** Mint `#CFE3C6`, Sand `#E0CF98`, Himmel `#A9C8E2`, Rosé `#E0B4B4`, Flieder `#C4B6E2`; Text `#1B2418`; Radius `10 10 0 0`; aktiver Reiter 52 px hoch und fett (700), die anderen 44 px und 500. Der aktive Reiter hat die Farbe der Karte nicht, er bleibt in seiner Farbe.
- **Text:** Überschriften Lora (500), Rest Figtree. Haupttext `#14231A`, gedämpft `#2B4533`, Grundschrift 15 bis 16 px.
- **Bedienelemente:** Hauptknopf `#14231A` mit Text `#E6EFE8`, Höhe 44. Auswahlfeld Grund `#DCE8D6`, Rand `#6E8F76`. Ablagefläche gestrichelt `#4A5C4F`.
- **Status auf heller Karte** (immer mit Text): Fertig `#17542C`, Wird verarbeitet `#6B4A00`, Fehlgeschlagen `#8A1F2B`. Die hellen Töne aus den dunklen Entwürfen dürfen hier nicht verwendet werden.
- **Nicht verwenden:** Schraffur auf der Karte, kräftig dunkle Naht, GROSSBUCHSTABEN-Beschriftungen.
- **Noch offen:** Karte und Reiterfarbe wechseln je Seite (Dokumente = Sand usw.), Smartphone-Breite (375 px), Umsetzung der übrigen Seiten, Kontrast mit einem Werkzeug prüfen (die Werte sind bisher nur nach Augenmaß gewählt).

## Offene Risiken

- **Screenshots:** Kein Playwright im Projekt. Vor Phase 3 klären, womit Bilder entstehen (Vorschau aus `.claude/launch.json` oder Browser-Skill). Ohne Bildkontrolle kein „fertig“ melden.
- **„Kompakt“ gegen „Raum statt Rahmen“:** Der Skill neigt zu luftig. Dichte muss in Phase 2 ausdrücklich gewählt werden.
- Fremde Skills oder Plugins nur nach Rückfrage installieren.
