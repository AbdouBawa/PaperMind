"""Zugriffsschutz vor allen Endpunkten (N04).

Sitzt als Middleware vor der ganzen App, darum ist jeder neue Endpunkt von selbst geschützt. Ausnahmen gibt es nur in
``PUBLIC``. Regeln:

- Ohne gesetztes Passwort antwortet das Backend nur Anfragen von diesem Rechner, auch wenn uvicorn im Netz lauscht.
- Mit Passwort braucht alles unter ``/api`` eine Anmeldung, auch auf diesem Rechner. Öffentlich ist nur die Oberfläche
  selbst (Seite und Skripte, keine Daten).
- Schreibende Anfragen von fremden Seiten werden immer abgelehnt.
"""

import ipaddress
import re
from typing import Protocol
from urllib.parse import urlsplit

from starlette.concurrency import run_in_threadpool
from starlette.requests import HTTPConnection
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

SESSION_COOKIE = "papermind_sitzung"

# Ohne Anmeldung erreichbar. Der Abo-Link des Kalenders (W02) trägt seinen eigenen Schlüssel
PUBLIC = (
    ("GET", re.compile(r"/api/auth/status")),
    ("POST", re.compile(r"/api/auth/login")),
    ("GET", re.compile(r"/api/calendar/feed/[^/]+\.ics")),
)

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# Steht eine davon in der Anfrage, sitzt ein Vermittler davor und die Adresse der Gegenstelle sagt nichts aus
FORWARDING_HEADERS = ("x-forwarded-for", "x-real-ip", "forwarded")


class Access(Protocol):
    @property
    def password_set(self) -> bool: ...
    @property
    def logged_in(self) -> bool: ...


class AccessService(Protocol):
    def access(self, key: str | None) -> Access: ...


def is_api_path(path: str) -> bool:
    """Weit gefasst: Auch ``/vorsatz/api/…`` zählt, falls uvicorn mit ``--root-path`` läuft."""
    return "api" in path.split("/")


def _is_loopback(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        return host is not None and ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _host_name(host_header: str) -> str | None:
    try:
        return urlsplit(f"//{host_header}").hostname
    except ValueError:
        return None


def _is_local(connection: HTTPConnection) -> bool:
    """Kommt die Anfrage von diesem Rechner? Der Host-Kopf zählt mit: Eine fremde Seite, deren Name auf 127.0.0.1
    zeigt (DNS-Rebinding), und ein Vermittler mit eigener Adresse im Netz fallen so auf."""
    client = connection.client
    return (
        client is not None
        and _is_loopback(client.host)
        and _is_loopback(_host_name(connection.headers.get("host", "")))
        and not any(name in connection.headers for name in FORWARDING_HEADERS)
    )


def _is_foreign_write(connection: HTTPConnection, method: str) -> bool:
    """Schickt eine andere Seite diese Anfrage? Mit Port verglichen, denn für ``SameSite`` zählt der Port nicht."""
    origin = connection.headers.get("origin")
    if method in SAFE_METHODS or origin is None:
        return False
    return urlsplit(origin).netloc.lower() != connection.headers.get("host", "").lower()


def _refusal(connection: HTTPConnection, method: str, access: Access) -> tuple[int, str, str] | None:
    """Status, Code und Meldung, wenn die Anfrage nicht durchdarf."""
    path = connection.scope["path"]
    if not access.password_set and not _is_local(connection):
        return (
            403,
            "local_only",
            "Im Netz erst nutzbar, wenn ein Passwort gesetzt ist (npm run passwort, siehe docs/betrieb.md).",
        )
    if _is_foreign_write(connection, method):
        return 403, "foreign_origin", "Diese Anfrage kommt von einer fremden Seite und wurde abgelehnt."
    if not access.password_set or access.logged_in or not is_api_path(path):
        return None
    if any(method == allowed and pattern.fullmatch(path) for allowed, pattern in PUBLIC):
        return None
    return 401, "login_required", "Bitte anmelden."


class AccessMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self._app(scope, receive, send)
            return
        connection = HTTPConnection(scope)
        service: AccessService = scope["app"].state.auth_service
        access = await run_in_threadpool(service.access, connection.cookies.get(SESSION_COOKIE))
        # WebSockets gibt es noch nicht. Kommt einer dazu, gilt für ihn dasselbe
        refusal = _refusal(connection, scope.get("method", "WEBSOCKET"), access)
        if refusal is None:
            await self._app(scope, receive, send)
        elif scope["type"] == "http":
            status, code, detail = refusal
            await JSONResponse({"detail": detail, "code": code}, status_code=status)(scope, receive, send)
        else:
            await send({"type": "websocket.close", "code": 1008})
