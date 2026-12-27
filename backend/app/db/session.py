"""Aufbau der Datenbankverbindung.

Die Anwendung kennt nur eine ``DATABASE_URL``. SQLite ist der Standard. Für
PostgreSQL genügt später eine andere URL, die SQLite-Sonderfälle unten greifen
dann nicht mehr.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import ORMExecuteState, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.migrate import migrate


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
    """Bringt den Aufbau auf den aktuellen Stand. Vorhandene Daten bleiben erhalten."""
    migrate(engine)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


class ReadOnlyError(RuntimeError):
    """Über eine nur lesende Sitzung sollte etwas geändert werden."""


@contextmanager
def read_only_session(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Sitzung, die jede Änderung mit ``ReadOnlyError`` abbricht. Für den Chat (F10): Er darf nur vorschlagen."""

    def refuse_flush(*_: object) -> None:
        raise ReadOnlyError("Diese Sitzung darf nur lesen.")

    def refuse_statement(state: ORMExecuteState) -> None:
        if not state.is_select:
            raise ReadOnlyError("Diese Sitzung darf nur lesen.")

    with factory() as session:
        event.listen(session, "before_flush", refuse_flush)
        event.listen(session, "do_orm_execute", refuse_statement)
        yield session
