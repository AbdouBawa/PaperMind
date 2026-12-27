#!/usr/bin/env bash
# Alle Prüfungen mit einem Befehl. Lokal, in den Git-Hooks und auf GitHub läuft genau dieses Skript.
#   scripts/check.sh           alles: Regeln, Formatierung, Typen, Schichten, Tests, Build   (npm run check)
#   scripts/check.sh schnell   ohne Tests und Build, für jeden Commit                        (npm run check:schnell)
# Die Prüfungen laufen gleichzeitig. Ausgegeben wird nur, was scheitert.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-alles}"
case "$MODE" in alles | schnell) ;; *) echo "Unbekannt: $MODE (erlaubt: schnell)" >&2; exit 2 ;; esac

BIN="$ROOT/backend/.venv/bin"
NODE="$ROOT/frontend/node_modules/.bin"
[ -x "$BIN/ruff" ] && [ -x "$NODE/oxlint" ] || { echo "Prüfwerkzeuge fehlen. Einmal ausführen: npm run setup" >&2; exit 1; }
LOGS="$(mktemp -d)"
trap 'rm -rf "$LOGS"' EXIT

NAMES=(); PIDS=()
run() { # Name, Ordner, Befehl …
  local name="$1" dir="$2"; shift 2
  (cd "$ROOT/$dir" && "$@") > "$LOGS/${#NAMES[@]}" 2>&1 &
  PIDS+=("$!"); NAMES+=("$name")
}

run "Oberfläche: Regeln (oxlint)"      frontend "$NODE/oxlint" --type-aware
run "Oberfläche: Format (Prettier)"    frontend "$NODE/prettier" --check --log-level warn .
run "Oberfläche: Typen (tsc)"          frontend "$NODE/tsc" --noEmit
run "Backend: Regeln (Ruff)"           backend  "$BIN/ruff" check .
run "Backend: Format (Ruff)"           backend  "$BIN/ruff" format --check .
run "Backend: Typen (mypy)"            backend  "$BIN/mypy"
run "Backend: Schichten (import-linter)" backend "$BIN/lint-imports"
if [ "$MODE" = alles ]; then
  run "Oberfläche: Tests (Vitest)"     frontend "$NODE/vitest" run
  run "Oberfläche: Build (Vite)"       frontend "$NODE/vite" build
  run "Backend: Tests (pytest)"        backend  "$BIN/pytest" tests -q
else
  run "Leitplanken unverändert"        backend  "$BIN/pytest" tests/test_leitplanken.py -q
fi

FAILED=0
for i in "${!NAMES[@]}"; do
  if wait "${PIDS[$i]}"; then
    echo "ok      ${NAMES[$i]}"
  else
    FAILED=$((FAILED + 1))
    echo "FEHLER  ${NAMES[$i]}"
    tail -n 60 "$LOGS/$i" | sed 's/^/        /'
  fi
done
[ "$FAILED" -eq 0 ] || { echo; echo "$FAILED von ${#NAMES[@]} Prüfungen gescheitert."; exit 1; }
echo; echo "Alle ${#NAMES[@]} Prüfungen bestanden (${SECONDS} s)."
