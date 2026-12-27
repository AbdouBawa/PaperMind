---
name: app-starten
description: PaperMind lokal starten und ausprobieren (Paperless, Backend, Oberfläche), Testdateien hochladen, Startfehler beheben. Nutzen, wenn die App laufen soll, ein Screenshot der echten App gebraucht wird oder etwas nicht startet.
---

# PaperMind starten

Drei Dienste, in dieser Reihenfolge. Befehle für Backend und Oberfläche stehen in `AGENTS.md`.

1. **Paperless** (Docker). Prüfen: `curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/api/` liefert 302 oder 200.
   Sonst `cd /Users/abdullah/LokaleKI/paperless && docker compose up -d` und etwa 30 Sekunden warten.
2. **Backend** auf Port 8001. Prüfen: `curl -s http://127.0.0.1:8001/api/health` zeigt `"reachable":true`.
3. **Oberfläche** auf Port 5174. In Claude Code die Vorschau aus `.claude/launch.json` nutzen.

Seiten: `/`, `/hochladen`, `/dokumente`, `/dokumente/<id>`, `/pruefen`, `/kalender`, `/chat`, `/einstellungen`.

## Ausprobieren

Testdateien liegen in `docs/testdaten/`. Upload per Befehl:

```bash
curl -s -X POST http://127.0.0.1:8001/api/uploads -F "file=@docs/testdaten/testrechnung.pdf" -F "document_type=Rechnung"
```

Danach `GET /api/uploads/<id>` abfragen, bis der Status `fertig` ist (dauert wenige Sekunden).

## Fehlerbilder

- „Address already in use“: Dienst läuft schon. Vorhandenen nutzen oder mit `lsof -i :8001` bzw. `:5174` den Prozess finden.
- „Paperless nicht erreichbar“ in der Seitenleiste: Schritt 1.
- „Paperless lehnt die Anmeldung ab“: Token in `backend/.env` falsch. Den Nutzer bitten, ihn zu prüfen, die Datei nicht selbst lesen.
- „Der PaperMind-Server antwortet nicht“: Backend läuft nicht.
- `No module named …`: `uv pip install --python backend/.venv/bin/python -r backend/requirements-dev.txt`
