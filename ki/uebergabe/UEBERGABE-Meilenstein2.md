# Übergabe: PaperMind, Start von Meilenstein 2 (KI)

Für eine neue KI-Sitzung. Lies danach `AGENTS.md`. Ältere Übergabe (M1, Setup): `ki/uebergabe/UEBERGABE-Refactoring.md`.
Antworte dem Nutzer auf Deutsch und kurz. Er liest ungern viel Text und hat bisher keine Erfahrung mit Python-Backends.

## Stand (2026-11-22)

- M1 fertig und getestet (58 Backend-, 44 Frontend-Tests grün). Echter Lauf gegen Paperless per `curl` dokumentiert.
- Start mit einem Befehl: `npm start` im Projektordner (Paperless, Backend :8001, Oberfläche :5173),
  `npm run stop` fährt Paperless herunter. Öffnen: http://127.0.0.1:5173. Details im README.
- Redesign „Karteikarte“ (siehe `ki/plaene/PLAN-Redesign.md`): Rahmen mit Reitern, **Hochladen und Prüfen fertig**.
  **Offen:** Dokumente, Detail, Dashboard, Chat, 404, danach `docs/design.md` neu und README anpassen.
  Das ist ein eigener Auftrag, nicht mit M2 mischen. Skill: `.claude/skills/frontend-schlicht`.
- **Nichts committet.** Offen im Arbeitsbaum: Setup (`AGENTS.md`, `.claude/`), Redesign, `scripts/`, `package.json`,
  neue Schriften in `frontend/package.json`. Commit und Push nur auf Anweisung.
- Attrappen: Prüfen (erfundene Daten aus `lib/reviewSamples.ts`), Chat, Zusammenfassung im Detail.

## Entscheidungen des Nutzers für M2

1. **Paperless-AI wird abgelöst.** Es lief bisher daneben und trug Tags und Zusatzinfos ein, funktionierte nach
   Meinung des Nutzers schlecht. Es steht im selben Compose-Projekt (`/Users/abdullah/LokaleKI/paperless`).
   `npm start` startet es nicht mehr mit. Nichts löschen, Abschalten nur auf Anweisung.
2. **Eingang in PaperMind vor Paperless.** Upload landet zuerst in einem Eingang des Backends, nicht direkt in Paperless.
   Paperless ist danach nur Archiv (Speicher, Suche, Vorschau). Paperless-Code nicht ändern, nur Einstellungen.
3. **Gewünschte Pipeline:**
   1. Datei im Eingang. 2. Prüfen, ob eine Textschicht (OCR-Layer) vorhanden ist. 3. Eigene OCR (Vision-Modell, z. B. über
   LM Studio, Port 1234). 4. Beide Texte vergleichen. 5. Stimmen sie überein, übernehmen. Weichen sie ab, landet das Dokument
   in „Prüfen“, der Mensch entscheidet. 6. KI-Extraktion aus dem bestätigten Text: Typ, Absender, Datum, Betrag, Fristen,
   Tags, Zusatzinfos. 7. Unsichere Felder prüft der Mensch, sichere gehen durch. 8. Erst dann Rückschreiben nach Paperless.
4. **Rückschreiben nur nach Prüfung.** Paperless-ngx kennt Tags, Korrespondent, Dokumenttyp, Datum, Titel, eigene Felder
   (Custom Fields) und Notizen. Heute schreibt PaperMind nur Titel und Typ (`PATCH /documents/{id}`).
5. Der vom Nutzer gewählte Typ steht in `uploads.gewaehlter_typ` und dient der KI als Musterlösung (Test: wann liegt die KI falsch).

## Vor dem Bauen klären (nicht raten)

- Paperless-API per Schema prüfen: http://localhost:8000/api/schema/ (Version 10): Custom Fields, Tags anlegen, ob `content`
  per PATCH beschreibbar ist, wie ein Upload mit eigenem Text aussieht.
- Paperless-OCR-Einstellung (Modus `skip` o. ä.) in der Paperless-Dokumentation prüfen, damit der eigene Text nicht überschrieben wird.
- Welches lokale Modell (LM Studio) für Text und welches für Vision. Projektnotizen: `/Users/abdullah/LokaleKI/PROJEKTSTAND.md`.
- Welche Felder und Tags genau, Struktur der Custom Fields.
- Keine Datenbank-Migrationen: Eingang und neue Status brauchen neue Tabellen oder Spalten. `backend/data/papermind.db` nur nach Rückfrage löschen.
- Handyzugang (Tailscale ist vorhanden) ist nicht eingerichtet, das Backend hört nur auf `127.0.0.1`. Eigener, späterer Schritt.

## Anforderungen aus dem Übungsblatt (M3 benotet)

KI-Logik und Schlüssel nur im Backend. Tokens geschützt. Tests auch dafür, wann die KI falsch liegt. Testdatensätze in die
Abgabe. Ehrliche Doku, auch was nicht funktioniert hat (für den Arbeitsbericht mitschreiben).

## Arbeitsweise

Erst ein kurzes Konzept mit Reihenfolge der Bauschritte vorlegen, abnehmen lassen, dann bauen (Regeln in `AGENTS.md`).
Backend-Endpunkte und Fehlerfälle bekommen pytest-Tests. Funktion einmal echt durchspielen.
Musterbescheide in Paperless (IDs 1 bis 4) nicht ändern, nichts in Paperless löschen.
