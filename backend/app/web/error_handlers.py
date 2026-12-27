"""Übersetzt Fehler in HTTP-Antworten.

Jede Antwort im Fehlerfall hat dieselbe Form::

    {"detail": "Verständliche deutsche Meldung", "code": "maschinenlesbarer_code"}

So kann die Oberfläche die Meldung direkt anzeigen und bei Bedarf auf den Code reagieren.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.errors import AppError

logger = logging.getLogger(__name__)

# Deutsche Meldungen für Fehler, die FastAPI selbst erzeugt (sonst käme z. B. „Not Found“ in der Oberfläche an)
HTTP_MESSAGES = {
    404: "Diese Adresse gibt es im Backend nicht. Läuft das Backend mit dem aktuellen Stand?",
    405: "Diese Aktion ist an dieser Adresse nicht erlaubt.",
}


def register_error_handlers(app: FastAPI) -> None:
    """Hängt die einheitliche Fehlerbehandlung an die FastAPI-App."""

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
        if error.status_code >= 500:
            logger.warning("Fehler %s: %s", error.code, error.detail)
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": error.detail, "code": error.code, **error.extra},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, error: StarletteHTTPException) -> JSONResponse:
        """404, 405 usw. von FastAPI selbst: deutsche Meldung im gewohnten Format."""
        detail = HTTP_MESSAGES.get(error.status_code, f"Anfrage nicht möglich (HTTP {error.status_code}).")
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": detail, "code": "not_found" if error.status_code == 404 else "http_error"},
            headers=getattr(error, "headers", None),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, error: Exception) -> JSONResponse:
        """Unerwartete Fehler protokollieren und als JSON melden. Ohne JSON hielte die Oberfläche es für tot."""
        logger.exception("Unerwarteter Fehler: %s", error)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Interner Fehler im Backend. Details stehen im Protokoll des Servers.",
                "code": "internal_error",
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, error: RequestValidationError) -> JSONResponse:
        """Formfehler der Anfrage (fehlendes Feld, falscher Datentyp) im selben Format melden."""
        fields = sorted({str(item["loc"][-1]) for item in error.errors() if item.get("loc")})
        where = f" ({', '.join(fields)})" if fields else ""
        return JSONResponse(
            status_code=422,
            content={
                "detail": f"Ungültige Eingabe{where}.",
                "code": "validation_error",
                "errors": [
                    {"field": ".".join(str(part) for part in item.get("loc", [])), "message": item.get("msg", "")}
                    for item in error.errors()
                ],
            },
        )
