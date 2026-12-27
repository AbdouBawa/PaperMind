"""Fehlerklassen der Anwendung, ohne Bezug zu FastAPI.

Wie daraus HTTP-Antworten werden, steht in ``app/web/error_handlers.py``.
"""

from typing import Any


class AppError(Exception):
    """Basisklasse für alle erwarteten Fehler der Anwendung."""

    status_code = 500
    code = "internal_error"

    def __init__(self, detail: str, *, extra: dict[str, Any] | None = None) -> None:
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


class ModelUnavailableError(AppError):
    """Ein lokales Modell (Suchmodell, Reranker) ließ sich nicht laden, z. B. ohne Internet beim ersten Start."""

    status_code = 503
    code = "model_unavailable"


class PaperlessError(AppError):
    """Paperless hat geantwortet, aber nicht wie erwartet (z. B. Fehler 500)."""

    status_code = 502
    code = "paperless_error"


class PaperlessServerError(PaperlessError):
    """Paperless hat selbst eine Störung (Fehler 5xx). Später kann dieselbe Anfrage gelingen."""


class PaperlessAuthError(PaperlessError):
    """Paperless lehnt den hinterlegten Token ab."""

    code = "paperless_auth_failed"


class ProtectedDocumentError(AppError):
    """Die Musterbescheide in Paperless ändert PaperMind nie."""

    status_code = 403
    code = "protected_document"


class PaperlessUnreachableError(PaperlessError):
    """Paperless ist gar nicht erreichbar (Verbindung abgelehnt, Zeitüberschreitung)."""

    status_code = 503
    code = "paperless_unreachable"
