# PaperMind

Dokumenten-App auf Basis von Paperless-ngx (Uni-Projekt „Angewandte LLMs“, Übungsblatt 02).
Meilenstein 1 (ohne KI) ist fertig, Meilenstein 2 bringt die KI ins Backend.
Ziel ist eine funktionierende, vorführbare Anwendung, kein Produktivsystem.
Architektur: `docs/architektur.md`, API: `docs/api.md`.

## Befehle (vom Projektordner aus)

- Backend starten: `backend/.venv/bin/uvicorn app.main:app --port 8001 --app-dir backend`
- Oberfläche starten: `npm --prefix frontend run dev` (öffnen unter http://127.0.0.1:5174, nicht `localhost`)
- Einrichten nach dem Klonen: `npm run setup` (Pakete und Git-Hooks)
- **Alles prüfen: `npm run check`** (etwa 10 s), ohne Tests und Build: `npm run check:schnell`
- Backend-Tests: `backend/.venv/bin/pytest backend/tests -q` (einzelner Test: Datei und `-k name` anhängen)
- Frontend-Tests: `npm --prefix frontend test`
- Neues Python-Paket: `uv pip install --python backend/.venv/bin/python <paket>` und in `backend/requirements.txt` eintragen

## Prüfungen

- Regeln stehen in `frontend/.oxlintrc.json` und `backend/pyproject.toml`. Sie laufen nach jeder Dateiänderung
  (Claude-Hook), vor jedem Commit und Push (Git-Hooks) und auf GitHub, überall über `scripts/check.sh`.
- `backend/tests/test_leitplanken.py` hält die Regeln selbst fest. Meldet eine Prüfung etwas, den Code ändern,
  nicht die Regel. Eine Regel ändert nur der Mensch.
- Altlasten (zu große Dateien von früher) stehen am Ende von `.oxlintrc.json`. Aufgeräumte Dateien dort streichen.

## Was gebaut wird

- Maßstab ist `docs/features/README.md`. Eine Funktion erst bauen, wenn ihre Datei `Freigabe: ja` trägt.
- Fällt auf, dass die KI selbst besser werden kann (Modell, Prompt, Lesen, Suche, Auswertung): in
  `docs/ki-verbesserungen.md` eintragen und dem Nutzer melden, nicht von selbst ändern.

## Was man dem Code nicht ansieht

- Der Paperless-Token steht nur in `backend/.env`. Nicht auslesen, nie ausgeben oder einchecken.
  Der Browser spricht nur mit `/api` des eigenen Backends, nie mit Paperless.
- KI-Logik und KI-Schlüssel gehören ausschließlich ins Backend.
- Die Musterbescheide in Paperless (IDs 1 bis 4) nicht ändern, in Paperless nichts löschen.
  Testuploads tragen automatisch den Titelpräfix `[PaperMind-Test]` (`UPLOAD_TITLE_PREFIX`).
- Paperless-API nicht raten: Schema unter http://localhost:8000/api/schema/. Der Client nutzt fest API-Version 10.
  Paperless-AI läuft parallel und ändert Titel und Tags neuer Dokumente kurz nach dem Import.
- Schemaänderung: `backend/app/db/models.py` ändern **und** eine Migration in `backend/app/db/migrations/versions/`
  anlegen (`test_migrationen.py` vergleicht beides). Das Backend sichert die Datenbank vorher selbst nach
  `backend/data/papermind-sicherung-<Zeit>.db`. Datenbank und Sicherungen nur nach Rückfrage löschen.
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
- README (kurz, für Fremde), `docs/betrieb.md` und `docs/einschraenkungen.md` aktuell halten. Attrappen und Einschränkungen ehrlich benennen.

## Skills und Agenten (Claude Code lädt sie selbst, andere Agents lesen die Datei bei Bedarf)

- `.claude/skills/frontend-schlicht/SKILL.md`: Oberfläche gestalten oder umgestalten
- `.claude/skills/app-starten/SKILL.md`: App starten, ausprobieren, Startfehler
- `.claude/skills/m3-weiterbauen/SKILL.md`: freigegebene Funktionen nacheinander selbstständig fertigbauen (nur auf Aufruf)
- `.claude/agents/reviewer.md`: unabhängige Durchsicht einer Änderung (nur lesend)
- `ki/`: Übergaben, Prompts und Pläne für KI-Sitzungen (`ki/README.md`). Neue Übergaben und Prompts dorthin, nicht in den Projektordner.
