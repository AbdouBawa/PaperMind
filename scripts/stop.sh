#!/usr/bin/env bash
# Fährt Paperless herunter (Backend und Oberfläche beendet man mit Strg+C im Start-Terminal).
PAPERLESS_DIR="${PAPERLESS_DIR:-/Users/abdullah/LokaleKI/paperless}"
[ -f "$PAPERLESS_DIR/docker-compose.yml" ] || { echo "Paperless-Ordner nicht gefunden: $PAPERLESS_DIR" >&2; exit 1; }
cd "$PAPERLESS_DIR" && docker compose stop paperless redis
