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

    # Suche: Reranker. Gemessen (docs/messungen.md): bge-reranker-v2-m3 hebt Recall@3 von 39 auf 47 von 53,
    # kostet etwa 1,4 s je Suche. Leer = aus.
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    # Lokale KI über LM Studio (OpenAI-kompatibel): Lesen (Vision-Modell) und Chat (Sprachmodell)
    lmstudio_url: str = "http://127.0.0.1:1234"
    reader_model: str = "lightonocr-3-0.8b"
    chat_model: str = "qwen/qwen3.5-9b"
    # Nach dem Upload lesen und indexieren. Aus = Verhalten wie in Meilenstein 1.
    read_after_upload: bool = True
    inbox_dir: Path = BACKEND_DIR / "data" / "eingang"

    # Eigene Datenbank (SQLite als Standard, PostgreSQL später über dieselbe URL möglich)
    database_url: str = DEFAULT_DATABASE_URL

    @field_validator("paperless_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Liest die Einstellungen genau einmal ein."""
    return Settings()
