#!/usr/bin/env bash
# Läuft vor jedem Terminal-Befehl von Claude Code (.claude/settings.json, PreToolUse).
# Sperrt das Überspringen der Git-Hooks. Wer es trotzdem schafft, fällt auf GitHub auf (dort läuft dieselbe Prüfung).
COMMAND="$(node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{try{process.stdout.write(JSON.parse(s).tool_input.command||"")}catch{}})')"
SKIP='git[^|;&]*[[:space:]](commit|push|merge|rebase|am|cherry-pick)[^|;&]*[[:space:]]--no-verify'
SHORT='git[^|;&]*[[:space:]]commit([[:space:]]+-[a-zA-Z]+)*[[:space:]]+-[a-zA-Z]*n[a-zA-Z]*([[:space:]]|$)'
HOOKS='core\.hookspath'
if [[ "$COMMAND" =~ $SKIP || "$COMMAND" =~ $SHORT ]] || { shopt -s nocasematch; [[ "$COMMAND" =~ $HOOKS ]]; }; then
  echo "Gesperrt: Die Prüfungen vor Commit und Push dürfen nicht übersprungen werden. Ursache beheben (npm run check)." >&2
  exit 2
fi
exit 0
