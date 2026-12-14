#!/usr/bin/env bash
# Startet alles für die lokale Arbeit: Paperless (Docker), Backend und Oberfläche.
# Aufruf: npm start   (Beenden mit Strg+C, Paperless bleibt an; npm run stop fährt es herunter)

set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PAPERLESS_DIR="${PAPERLESS_DIR:-/Users/abdullah/LokaleKI/paperless}"
PAPERLESS_URL="http://localhost:8000"
BACKEND_PORT=8001
FRONTEND_PORT=5174

fail() { echo "Fehler: $1" >&2; exit 1; }

port_busy() { lsof -iTCP:"$1" -sTCP:LISTEN -P >/dev/null 2>&1; }

# --- Voraussetzungen -------------------------------------------------------
[ -x "$ROOT/backend/.venv/bin/uvicorn" ] || fail "Backend-Umgebung fehlt (backend/.venv). Siehe README, Abschnitt Start."
[ -f "$ROOT/backend/.env" ] || fail "backend/.env fehlt (Vorlage: .env.example, Paperless-Token eintragen)."
[ -d "$ROOT/frontend/node_modules" ] || { echo "Frontend-Pakete fehlen, installiere …"; npm --prefix "$ROOT/frontend" install || fail "npm install fehlgeschlagen."; }
port_busy "$BACKEND_PORT" && fail "Port $BACKEND_PORT ist belegt (läuft das Backend schon?). Prozess beenden und neu starten."
port_busy "$FRONTEND_PORT" && fail "Port $FRONTEND_PORT ist belegt (läuft die Oberfläche schon?). Prozess beenden und neu starten."

# --- Paperless -------------------------------------------------------------
paperless_up() { [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$PAPERLESS_URL/api/")" != "000" ]; }

if paperless_up; then
  echo "Paperless läuft bereits."
else
  command -v docker >/dev/null 2>&1 || fail "Docker nicht gefunden. OrbStack starten."
  docker info >/dev/null 2>&1 || fail "Docker läuft nicht. OrbStack starten und noch einmal versuchen."
  [ -f "$PAPERLESS_DIR/docker-compose.yml" ] || fail "Paperless-Ordner nicht gefunden: $PAPERLESS_DIR (Variable PAPERLESS_DIR setzen)."
  echo "Starte Paperless (ohne Paperless-AI) …"
  (cd "$PAPERLESS_DIR" && docker compose up -d redis paperless) || fail "Paperless konnte nicht gestartet werden."
  printf "Warte auf Paperless"
  for _ in $(seq 1 90); do
    paperless_up && break
    printf "."; sleep 2
  done
  echo
  paperless_up || fail "Paperless antwortet nach 3 Minuten nicht. Logs: cd $PAPERLESS_DIR && docker compose logs paperless"
fi

# --- Backend und Oberfläche ------------------------------------------------
PIDS=()
cleanup() {
  echo; echo "Beende Backend und Oberfläche …"
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null; done
  wait 2>/dev/null
  echo "Paperless läuft weiter. Herunterfahren mit: npm run stop"
}
trap cleanup INT TERM

"$ROOT/backend/.venv/bin/uvicorn" app.main:app --port "$BACKEND_PORT" --app-dir "$ROOT/backend" --reload --reload-dir "$ROOT/backend/app" &
PIDS+=($!)
npm --prefix "$ROOT/frontend" run dev -- --port "$FRONTEND_PORT" --strictPort &
PIDS+=($!)

printf "Warte auf die Oberfläche"
for _ in $(seq 1 30); do
  curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$FRONTEND_PORT/" && break
  printf "."; sleep 1
done
echo
echo
echo "  PaperMind:  http://127.0.0.1:$FRONTEND_PORT"
echo "  Paperless:  $PAPERLESS_URL"
echo "  Beenden:    Strg+C"
echo

wait
