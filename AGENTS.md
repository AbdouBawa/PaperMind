# PaperMind

Dokumenten-App auf Basis von Paperless-ngx (Uni-Projekt „Angewandte LLMs“, Übungsblatt 02).
Meilenstein 1 (ohne KI) ist fertig, Meilenstein 2 bringt die KI ins Backend.
Ziel ist eine funktionierende, vorführbare Anwendung, kein Produktivsystem.
Architektur: `docs/architektur.md`, API: `docs/api.md`.

## Befehle (vom Projektordner aus)

- Backend starten: `backend/.venv/bin/uvicorn app.main:app --port 8001 --app-dir backend`
- Oberfläche starten: `npm --prefix frontend run dev` (öffnen unter http://127.0.0.1:5173, nicht `localhost`)
- Backend-Tests: `backend/.venv/bin/pytest backend/tests -q` (einzelner Test: Datei und `-k name` anhängen)
- Frontend prüfen: `npm --prefix frontend run typecheck`, `npm --prefix frontend test`, `npm --prefix frontend run build`
- Neues Python-Paket: `uv pip install --python backend/.venv/bin/python <paket>` und in `backend/requirements.txt` eintragen

## Was man dem Code nicht ansieht

- Der Paperless-Token steht nur in `backend/.env`. Nicht auslesen, nie ausgeben oder einchecken.
  Der Browser spricht nur mit `/api` des eigenen Backends, nie mit Paperless.
- KI-Logik und KI-Schlüssel gehören ausschließlich ins Backend.
- Die Musterbescheide in Paperless (IDs 1 bis 4) nicht ändern, in Paperless nichts löschen.
  Testuploads tragen automatisch den Titelpräfix `[PaperMind-Test]` (`UPLOAD_TITLE_PREFIX`).
- Paperless-API nicht raten: Schema unter http://localhost:8000/api/schema/. Der Client nutzt fest API-Version 10.
  Paperless-AI läuft parallel und ändert Titel und Tags neuer Dokumente kurz nach dem Import.
- Es gibt keine Datenbank-Migrationen. Bei einer Schemaänderung die Datei `backend/data/papermind.db`
  nur nach Rückfrage löschen.
- Tailwind 4: Konfiguration steht in `frontend/src/index.css`, es gibt keine `tailwind.config.js`.
- Code englisch, Kommentare, UI-Texte, Fehlermeldungen und Commit-Messages deutsch
  („Backend: …“, „Frontend: …“).

## Arbeitsweise

- Bei größeren Aufgaben erst einen kurzen Plan nennen. Bei Gestaltung und bei allem, was
  Paperless verändert, vor dem Bauen fragen.
- Nach jeder Änderung die passenden Befehle ausführen. Oberflächenänderungen im Browser ansehen
  (Desktop und 375 px Breite) und das Ergebnis nennen, nicht nur „läuft“.
- Tests sind hier Mittel, kein Ziel. Vorhandene Tests grün halten, neue Backend-Endpunkte und
  Fehlerfälle bekommen einen pytest-Test, für reines Aussehen schreibt man keine. Wichtiger ist,
  die Funktion einmal echt durchzuspielen.
- Commit und Push nur auf Anweisung.
- README und `docs/` aktuell halten. Attrappen und Einschränkungen ehrlich benennen.

## Skills und Agenten (Claude Code lädt sie selbst, andere Agents lesen die Datei bei Bedarf)

- `.claude/skills/frontend-schlicht/SKILL.md`: Oberfläche gestalten oder umgestalten
- `.claude/skills/app-starten/SKILL.md`: App starten, ausprobieren, Startfehler
- `.claude/agents/reviewer.md`: unabhängige Durchsicht einer Änderung (nur lesend)
- `ki/`: Übergaben, Prompts und Pläne für KI-Sitzungen (`ki/README.md`). Neue Übergaben und Prompts dorthin, nicht in den Projektordner.
