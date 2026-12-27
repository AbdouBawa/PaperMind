#!/usr/bin/env bash
# Läuft nach jeder Dateiänderung durch Claude Code (.claude/settings.json, PostToolUse).
# Formatiert die geänderte Datei und prüft sie. Fehler gehen mit Exit-Code 2 sofort an die KI zurück.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FILE="$(node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{try{process.stdout.write(JSON.parse(s).tool_input.file_path||"")}catch{}})')"
[ -f "$FILE" ] || exit 0
BIN="$ROOT/backend/.venv/bin"
NODE="$ROOT/frontend/node_modules/.bin"

case "$FILE" in
  "$ROOT"/frontend/*.ts | "$ROOT"/frontend/*.tsx)
    cd "$ROOT/frontend" || exit 0
    OUTPUT="$("$NODE/prettier" --write --log-level warn "$FILE" 2>&1 && "$NODE/oxlint" --type-aware "$FILE" 2>&1)" && exit 0
    ;;
  "$ROOT"/backend/*.py)
    cd "$ROOT/backend" || exit 0
    # Ungenutzte Importe nur melden, nicht löschen: Oft folgt der Code dazu erst in der nächsten Änderung
    OUTPUT="$("$BIN/ruff" format -q "$FILE" 2>&1 && "$BIN/ruff" check --output-format concise "$FILE" 2>&1)" && exit 0
    ;;
  *) exit 0 ;;
esac
{ echo "Prüfung gescheitert für ${FILE#"$ROOT"/}. Im Code beheben, nicht die Regel abschalten:"; echo "$OUTPUT" | tail -n 40; } >&2
exit 2
