"""Prüfung hochgeladener Dateien, bevor sie an Paperless gehen.

Geprüft werden Dateiendung, tatsächlicher Dateianfang (Signatur) und Größe.
Die Endung allein reicht nicht: Eine umbenannte Textdatei soll nicht als PDF
durchgehen.
"""

from dataclasses import dataclass
from pathlib import PurePath

from app.errors import EmptyFileError, FileTooLargeError, UnsupportedFileTypeError

# Erlaubte Endungen und der Medientyp, der an Paperless gemeldet wird
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
}

ALLOWED_LABEL = "PDF, PNG, JPG, JPEG, TIFF"

# Typische erste Bytes der erlaubten Formate
_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/tiff": (b"II*\x00", b"MM\x00*"),
}


@dataclass(frozen=True)
class ValidatedFile:
    filename: str
    mime_type: str
    content: bytes

    @property
    def stem(self) -> str:
        """Dateiname ohne Endung, als Vorschlag für den Titel."""
        return PurePath(self.filename).stem


def clean_filename(raw_name: str | None) -> str:
    """Entfernt Pfadanteile und Steuerzeichen aus dem vom Browser gemeldeten Namen."""
    name = (raw_name or "").replace("\\", "/").split("/")[-1]
    name = "".join(char for char in name if char.isprintable()).strip()
    return name[:255] or "unbenannt"


def validate_file(raw_name: str | None, content: bytes, max_bytes: int) -> ValidatedFile:
    """Wirft eine passende Ausnahme, wenn die Datei nicht angenommen wird."""
    filename = clean_filename(raw_name)
    extension = PurePath(filename).suffix.lower()
    mime_type = ALLOWED_EXTENSIONS.get(extension)
    if mime_type is None:
        shown = extension or "ohne Endung"
        raise UnsupportedFileTypeError(
            f"„{filename}“ hat ein nicht unterstütztes Format ({shown}). Erlaubt: {ALLOWED_LABEL}."
        )
    if not content:
        raise EmptyFileError(f"„{filename}“ ist leer.")
    if len(content) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise FileTooLargeError(f"„{filename}“ ist größer als die erlaubten {limit_mb} MB.")
    if not _signature_matches(mime_type, content):
        raise UnsupportedFileTypeError(
            f"„{filename}“ sieht nicht wie eine {extension[1:].upper()}-Datei aus. "
            "Der Inhalt passt nicht zur Endung."
        )
    return ValidatedFile(filename=filename, mime_type=mime_type, content=content)


def _signature_matches(mime_type: str, content: bytes) -> bool:
    if mime_type == "application/pdf":
        # Manche PDFs haben vor der Kennung noch ein paar Bytes Vorspann
        return b"%PDF-" in content[:1024]
    return content.startswith(_SIGNATURES[mime_type])
