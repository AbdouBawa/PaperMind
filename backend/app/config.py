"""Zentrale Konfiguration des Backends.

Alle Werte kommen aus Umgebungsvariablen oder aus ``backend/.env``.
Der Paperless-Token wird als ``SecretStr`` gehalten, damit er nicht versehentlich
in Logs, Fehlermeldungen oder ``repr``-Ausgaben landet.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Ordner ``backend/`` (eine Ebene über ``app/``)
BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_URL = f"sqlite:///{BACKEND_DIR / 'data' / 'papermind.db'}"


class Settings(BaseSettings):
    """Einstellungen, die pro Installation unterschiedlich sein können."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Paperless-ngx
    paperless_url: str = "http://localhost:8000"
    paperless_api_token: SecretStr = SecretStr("")
    paperless_timeout_seconds: float = Field(default=30.0, gt=0)

    # Uploads
    max_upload_mb: int = Field(default=50, gt=0)
    upload_title_prefix: str = ""

    # Scan-Ordner: Neue PDFs und Bilder darin nimmt PaperMind von selbst an (F01). Leer = aus.
    # Nicht der consume-Ordner von Paperless, sonst greifen beide nach derselben Datei.
    scan_folder: str = ""
    # Der Scanner liefert Vorder- und Rückseite: Zwei Seiten zählen dann als ein Blatt in der Kiste (F02)
    scan_duplex: bool = False

    # Sichere Angaben der KI ohne Klick in Paperless eintragen (F06). Aus, bis der Nutzer die Fehlerquote kennt
    # (docs/messungen.md) und selbst einschaltet. Was ein Mensch bestätigt, wird immer eingetragen.
    paperless_auto_write: bool = False
    # Hintergrundläufe: Übergabe an Paperless, bestätigte Angaben eintragen, Scan-Ordner. Nur in Tests aus
    paperless_sync: bool = True

    # Suche: Reranker. Gemessen (docs/messungen.md): bge-reranker-v2-m3 hebt Recall@3 von 39 auf 47 von 53,
    # kostet etwa 1,4 s je Suche. Leer = aus.
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    # Lokale KI über LM Studio (OpenAI-kompatibel): Lesen (Vision-Modell) und Chat (Sprachmodell)
    lmstudio_url: str = "http://127.0.0.1:1234"
    reader_model: str = "lightonocr-3-0.8b"
    # Ein großes Modell für Chat und Extraktion, damit nur eines geladen sein muss (32 GB Arbeitsspeicher).
    # Gemma 4 26B-A4B in LM Studio mit 16.384 Tokens Kontext laden (Kurztest und Messung: docs/messungen.md).
    chat_model: str = "google/gemma-4-26b-a4b"
    # Kontext, mit dem die App ein in der Modellwahl gewähltes Modell in LM Studio lädt
    # Nach so vielen Minuten ohne Frage, Upload, Lesen und Auswerten wirft das Backend die Modelle aus. 0 = nie.
    model_idle_minutes: int = Field(default=30, ge=0)
    chat_context_length: int = Field(default=16384, ge=4096)
    # So viele gefundene Abschnitte bekommt der Chat. Mehr findet öfter die richtige Stelle, kostet aber Antwortzeit.
    # Höchstens 20 (so viele Kandidaten liefert die Suche); 10 Abschnitte sind etwa 5.000 Tokens, passt in 16.384.
    chat_top_k: int = Field(default=5, ge=1, le=20)
    # KI-Extraktion (Typ und Felder) nach dem Lesen. Modell nach Messung wählen (docs/messungen.md).
    extraction_model: str = "google/gemma-4-26b-a4b"
    extract_after_read: bool = True
    # Höchstens so viele Zeichen gelesener Text gehen in den Prompt. 36.000 Zeichen passen in 16.384 Tokens Kontext
    extraction_max_chars: int = Field(default=36000, gt=1000)
    # Nach dem Upload lesen und indexieren. Aus = Verhalten wie in Meilenstein 1.
    read_after_upload: bool = True
    inbox_dir: Path = BACKEND_DIR / "data" / "eingang"

    # Gebaute Oberfläche, die das Backend für den Zugriff im Heimnetz selbst ausliefert (N04)
    frontend_dist: Path = BACKEND_DIR.parent / "frontend" / "dist"

    # Eigene Datenbank (SQLite als Standard, PostgreSQL später über dieselbe URL möglich)
    database_url: str = DEFAULT_DATABASE_URL

    @field_validator("paperless_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @field_validator("scan_folder")
    @classmethod
    def _strip_scan_folder(cls, value: str) -> str:
        return value.strip()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Liest die Einstellungen genau einmal ein."""
    return Settings()
