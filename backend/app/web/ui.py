"""Liefert die gebaute Oberfläche aus (``npm --prefix frontend run build``).

Fürs Heimnetz: Dort ist nur das Backend erreichbar, der Entwicklungsserver von Vite bleibt auf 127.0.0.1.
"""

import os
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.routing import Match, Mount
from starlette.staticfiles import StaticFiles
from starlette.types import Receive, Scope, Send

from app.errors import NotFoundError
from app.web.access import is_api_path


class _UiFiles(StaticFiles):
    def __init__(self, directory: Path) -> None:
        super().__init__(directory=directory, check_dir=False)
        self._index = directory / "index.html"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not self._index.is_file():
            raise NotFoundError("Die Oberfläche ist noch nicht gebaut. Bauen mit: npm --prefix frontend run build")
        await super().__call__(scope, receive, send)

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            # Seiten wie /dokumente/4 kennt nur die Oberfläche. Eine fehlende Datei bleibt ein Fehler
            if error.status_code != 404 or Path(path).suffix:
                raise
        return await super().get_response("index.html", scope)

    def file_response(
        self, full_path: str | os.PathLike[str], stat_result: os.stat_result, scope: Scope, status_code: int = 200
    ) -> Response:
        response = super().file_response(full_path, stat_result, scope, status_code)
        # Nach einem neuen Bau soll das Handy nicht die alte Seite zeigen
        response.headers["Cache-Control"] = "no-cache"
        return response


class UiMount(Mount):
    """Alles außer der API. Unbekannte Adressen unter ``/api`` bleiben beim gewohnten 404 als JSON."""

    def __init__(self, directory: Path) -> None:
        super().__init__("/", app=_UiFiles(directory), name="oberflaeche")

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        if scope["type"] == "http" and is_api_path(scope["path"]):
            return Match.NONE, {}
        return super().matches(scope)
