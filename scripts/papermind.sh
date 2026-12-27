#!/usr/bin/env bash
# PaperMind starten, beenden, neu starten.
# Aufruf: scripts/papermind.sh start|stop|restart|status   (kurz: npm start / npm stop / npm run restart / npm run status)
#   start    Paperless (falls aus), Backend (8001) und Oberfläche (5174) im Hintergrund starten
#            "start heimnetz" (auch "restart heimnetz") macht PaperMind im eigenen WLAN erreichbar, nur mit gesetztem Passwort
#   stop     Modelle in LM Studio auswerfen, dann Backend und Oberfläche beenden (Paperless bleibt an)
#            "stop keep" lässt die Modelle geladen, "stop all" beendet auch Paperless
#   restart  stop und start (Paperless und Modelle bleiben, keine Ladezeit)
# Beendet werden nur Prozesse, die dieses Skript gestartet hat (PIDs in .run/). Logs: .run/backend.log, .run/frontend.log

set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PAPERLESS_DIR="${PAPERLESS_DIR:-/Users/abdullah/LokaleKI/paperless}"
PAPERLESS_URL="http://localhost:8000"
BACKEND_PORT="${BACKEND_PORT:-8001}"
FRONTEND_PORT="${FRONTEND_PORT:-5174}"
RUN="${RUN_DIR:-$ROOT/.run}"

fail() { echo "Fehler: $1" >&2; exit 1; }
port_pid() { lsof -tiTCP:"$1" -sTCP:LISTEN -P 2>/dev/null | head -1; }
paperless_up() { [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$PAPERLESS_URL/api/")" != "000" ]; }
alive() { [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; }
pid_of() { cat "$RUN/$1.pid" 2>/dev/null; }

# Prozess samt Kindern beenden (uvicorn --reload und vite starten Unterprozesse)
kill_tree() {
  local pid="$1" child
  for child in $(pgrep -P "$pid" 2>/dev/null); do kill_tree "$child"; done
  kill "$pid" 2>/dev/null
}

stop_one() { # Name, Port
  local name="$1" port="$2" pid
  pid="$(pid_of "$name")"
  if alive "$pid"; then
    kill_tree "$pid"
    for _ in $(seq 1 20); do alive "$pid" || break; sleep 0.25; done
    alive "$pid" && kill -9 "$pid" 2>/dev/null
    echo "  $name beendet."
  else
    echo "  $name läuft nicht (von diesem Skript gestartet)."
  fi
  rm -f "$RUN/$name.pid"
  local other; other="$(port_pid "$port")"
  [ -n "$other" ] && echo "  Hinweis: Port $port ist noch von Prozess $other belegt, der nicht von diesem Skript stammt. Er wird nicht beendet."
  return 0
}

start_paperless() {
  if paperless_up; then echo "Paperless läuft bereits."; return; fi
  command -v docker >/dev/null 2>&1 || fail "Docker nicht gefunden. OrbStack starten."
  docker info >/dev/null 2>&1 || fail "Docker läuft nicht. OrbStack starten und noch einmal versuchen."
  [ -f "$PAPERLESS_DIR/docker-compose.yml" ] || fail "Paperless-Ordner nicht gefunden: $PAPERLESS_DIR (Variable PAPERLESS_DIR setzen)."
  echo "Starte Paperless (ohne Paperless-AI) …"
  (cd "$PAPERLESS_DIR" && docker compose up -d redis paperless) || fail "Paperless konnte nicht gestartet werden."
  printf "Warte auf Paperless"
  for _ in $(seq 1 90); do paperless_up && break; printf "."; sleep 2; done
  echo
  paperless_up || fail "Paperless antwortet nach 3 Minuten nicht. Logs: cd $PAPERLESS_DIR && docker compose logs paperless"
}

password_cmd() { (cd "$ROOT" && PYTHONPATH=backend backend/.venv/bin/python -m app.features.auth.command "$1"); }

check_option() { # leer oder heimnetz
  case "${1:-}" in
    "") ;;
    heimnetz) password_cmd pruefen || fail "Nicht im Heimnetz freigegeben, es wurde nichts gestartet." ;;
    *) fail "Unbekannt: $1 (erlaubt: heimnetz)" ;;
  esac
}

# Heimnetz: Das Backend liefert die gebaute Oberfläche selbst aus. Vite bleibt auf 127.0.0.1
build_ui() {
  echo "Baue die Oberfläche fürs Heimnetz …"
  npm --prefix "$ROOT/frontend" run build >/dev/null || fail "Die Oberfläche ließ sich nicht bauen (npm --prefix frontend run build)."
}

start_all() {
  local host=127.0.0.1
  check_option "${1:-}"
  [ "${1:-}" = heimnetz ] && host=0.0.0.0
  [ -x "$ROOT/backend/.venv/bin/uvicorn" ] || fail "Backend-Umgebung fehlt (backend/.venv). Siehe README, Abschnitt Start."
  [ -f "$ROOT/backend/.env" ] || fail "backend/.env fehlt (Vorlage: .env.example, Paperless-Token eintragen)."
  [ -d "$ROOT/frontend/node_modules" ] || { echo "Frontend-Pakete fehlen, installiere …"; npm --prefix "$ROOT/frontend" install || fail "npm install fehlgeschlagen."; }
  mkdir -p "$RUN"
  alive "$(pid_of backend)" && fail "Das Backend läuft schon (Prozess $(pid_of backend)). Mit restart neu starten."
  alive "$(pid_of frontend)" && fail "Die Oberfläche läuft schon (Prozess $(pid_of frontend)). Mit restart neu starten."
  [ -n "$(port_pid $BACKEND_PORT)" ] && fail "Port $BACKEND_PORT ist von einem fremden Prozess belegt ($(port_pid $BACKEND_PORT)). Bitte selbst beenden."
  [ -n "$(port_pid $FRONTEND_PORT)" ] && fail "Port $FRONTEND_PORT ist von einem fremden Prozess belegt ($(port_pid $FRONTEND_PORT)). Bitte selbst beenden."

  [ "$host" = 127.0.0.1 ] || build_ui
  start_paperless

  nohup "$ROOT/backend/.venv/bin/uvicorn" app.main:app --host "$host" --port "$BACKEND_PORT" --app-dir "$ROOT/backend" \
    --reload --reload-dir "$ROOT/backend/app" >"$RUN/backend.log" 2>&1 &
  echo $! >"$RUN/backend.pid"
  (cd "$ROOT/frontend" && nohup ./node_modules/.bin/vite --port "$FRONTEND_PORT" --strictPort >"$RUN/frontend.log" 2>&1 &
   echo $! >"$RUN/frontend.pid")

  printf "Warte auf Backend und Oberfläche"
  for _ in $(seq 1 60); do
    curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$BACKEND_PORT/api/health" &&
      curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$FRONTEND_PORT/" && break
    alive "$(pid_of backend)" && alive "$(pid_of frontend)" || { echo; fail "Ein Prozess ist abgestürzt. Siehe $RUN/backend.log und $RUN/frontend.log"; }
    printf "."; sleep 1
  done
  echo
  echo
  echo "  PaperMind:  http://127.0.0.1:$FRONTEND_PORT"
  [ "$host" = 127.0.0.1 ] || echo "  Heimnetz:   http://$(ipconfig getifaddr en0 2>/dev/null || hostname):$BACKEND_PORT (mit Passwort)"
  echo "  Paperless:  $PAPERLESS_URL"
  echo "  Beenden:    npm stop     Neu starten: npm run restart     Logs: $RUN/"
  echo "  (LM Studio mit Gemma 4 muss selbst laufen.)"
}

eject_models() {
  alive "$(pid_of backend)" || { echo "Modelle nicht ausgeworfen (Backend läuft nicht). Notfalls in LM Studio auswerfen."; return; }
  printf "Werfe Modelle in LM Studio aus … "
  local code session
  # Mit gesetztem Passwort braucht auch das Skript eine Sitzung (zwei Minuten gültig, nicht in der Prozessliste sichtbar)
  session="$(password_cmd sitzung 2>/dev/null)"
  code="$(printf 'Cookie: papermind_sitzung=%s' "$session" |
    curl -s -o /dev/null -w '%{http_code}' --max-time 60 -H @- -X POST "http://127.0.0.1:$BACKEND_PORT/api/models/eject")"
  case "$code" in
    200) echo "fertig." ;;
    409) echo "übersprungen (es wird gerade gelesen oder ausgewertet). Das Backend wirft sie nach Leerlauf von selbst aus." ;;
    *) echo "nicht möglich (Antwort $code). Notfalls in LM Studio auswerfen." ;;
  esac
}

stop_all() {
  local keep=no all=no arg
  for arg in "$@"; do
    case "$arg" in keep) keep=yes ;; all) all=yes ;; esac
  done
  [ "$keep" = yes ] || eject_models
  echo "Beende Backend und Oberfläche …"
  stop_one frontend "$FRONTEND_PORT"
  stop_one backend "$BACKEND_PORT"
  if [ "$all" = yes ]; then
    [ -f "$PAPERLESS_DIR/docker-compose.yml" ] || fail "Paperless-Ordner nicht gefunden: $PAPERLESS_DIR"
    echo "Fahre Paperless herunter …"
    (cd "$PAPERLESS_DIR" && docker compose stop paperless redis)
  else
    echo "Paperless läuft weiter (ganz beenden: npm run stop -- all)."
  fi
}

status() {
  for pair in "backend:$BACKEND_PORT" "frontend:$FRONTEND_PORT"; do
    name="${pair%%:*}"; port="${pair##*:}"
    if alive "$(pid_of "$name")"; then echo "$name: läuft (Prozess $(pid_of "$name"), Port $port)"
    elif [ -n "$(port_pid "$port")" ]; then echo "$name: Port $port belegt von fremdem Prozess $(port_pid "$port")"
    else echo "$name: aus"; fi
  done
  paperless_up && echo "Paperless: läuft" || echo "Paperless: aus"
}

case "${1:-}" in
  start) shift; start_all "$@" ;;
  stop) shift; stop_all "$@" ;;
  restart) shift; check_option "${1:-}"; stop_all keep; start_all "$@" ;;
  status) status ;;
  *) echo "Aufruf: $0 start [heimnetz]|stop [keep] [all]|restart [heimnetz]|status" >&2; exit 2 ;;
esac
