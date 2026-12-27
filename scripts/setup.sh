#!/usr/bin/env bash
# Einmal nach dem Klonen: Pakete installieren und Git-Hooks einschalten. Mehrfaches Ausführen schadet nicht.
set -eu
cd "$(dirname "${BASH_SOURCE[0]}")/.."
command -v uv >/dev/null || { echo "uv fehlt: https://docs.astral.sh/uv/" >&2; exit 1; }
[ -x backend/.venv/bin/python ] || uv venv backend/.venv --python 3.12
# UV_TORCH_BACKEND=cpu (auf GitHub gesetzt) spart dort mehrere GB Grafikkarten-Pakete
uv pip install --python backend/.venv/bin/python -r backend/requirements-dev.txt
npm --prefix frontend ci
# In der abgegebenen Zip-Datei gibt es kein Git-Repository, dann entfallen die Hooks
if [ -e .git ]; then git config core.hooksPath .githooks; fi
echo "Fertig. Prüfen mit: npm run check"
