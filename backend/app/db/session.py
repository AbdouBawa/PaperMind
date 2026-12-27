"""Aufbau der Datenbankverbindung.

Die Anwendung kennt nur eine ``DATABASE_URL``. SQLite ist der Standard. Für
PostgreSQL genügt später eine andere URL, die SQLite-Sonderfälle unten greifen
dann nicht mehr.
"""

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base


def create_db_engine(database_url: str) -> Engine:
    """Erzeugt die Engine und kümmert sich um die Eigenheiten von SQLite."""
    url = make_url(database_url)
    options: dict[str, Any] = {}
    if url.get_backend_name() == "sqlite":
        # FastAPI nutzt mehrere Threads, SQLite erlaubt das nur mit dieser Option
        options["connect_args"] = {"check_same_thread": False}
        if url.database in (None, "", ":memory:"):
            # Datenbank im Arbeitsspeicher (Tests): alle Sitzungen teilen eine Verbindung
            options["poolclass"] = StaticPool
        else:
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(database_url, **options)


def init_db(engine: Engine) -> None:
    """Legt fehlende Tabellen an. Vorhandene Daten bleiben unberührt."""
    Base.metadata.create_all(engine)
    if engine.dialect.name == "sqlite":
        # Stichwortindex für die Suche. ``rowid`` ist die ID aus ``chunks``. Umlaute werden gefaltet.
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5("
                    "embed_text, tokenize='unicode61 remove_diacritics 2')"
                )
            )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
