"""Eigene Fehlerklassen und ihre Übersetzung in HTTP-Antworten.

Jede Antwort im Fehlerfall hat dieselbe Form::

    {"detail": "Verständliche deutsche Meldung", "code": "maschinenlesbarer_code"}

So kann die Oberfläche die Meldung direkt anzeigen und bei Bedarf auf den Code reagieren.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Basisklasse für alle erwarteten Fehler der Anwendung."""

    status_code = 500
    code = "internal_error"

    def __init__(self, detail: str, *, extra: dict | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        # Zusätzliche Felder für die Antwort, z. B. die ID eines gespeicherten Uploads
        self.extra = extra or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"


class UnsupportedFileTypeError(AppError):
    status_code = 415
    code = "unsupported_file_type"


class FileTooLargeError(AppError):
    status_code = 413
    code = "file_too_large"


class EmptyFileError(AppError):
    status_code = 400
    code = "empty_file"


class PaperlessError(AppError):
    """Paperless hat geantwortet, aber nicht wie erwartet (z. B. Fehler 500)."""

    status_code = 502
    code = "paperless_error"


class PaperlessAuthError(PaperlessError):
    """Paperless lehnt den hinterlegten Token ab."""

    code = "paperless_auth_failed"


class PaperlessUnreachableError(PaperlessError):
    """Paperless ist gar nicht erreichbar (Verbindung abgelehnt, Zeitüberschreitung)."""

    status_code = 503
    code = "paperless_unreachable"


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
