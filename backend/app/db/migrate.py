"""Bringt die Datenbank beim Start auf den aktuellen Aufbau (Alembic), mit Sicherung davor.

Drei Fälle: Eine leere Datenbank bekommt alle Schritte. Eine von vor den Migrationen (ohne ``alembic_version``) auch,
der erste Schritt lässt vorhandene Tabellen stehen. Eine aktuelle Datenbank wird nicht angefasst.
"""

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect

logger = logging.getLogger(__name__)


class UnknownRevisionError(RuntimeError):
    """Die Datenbank ist neuer als der Code."""


MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    return config


def backup_sqlite(source: Path) -> Path:
    """Kopiert die Datenbank über die SQLite-Sicherung, die auch im Betrieb einen vollständigen Stand liefert."""
    # Mit Mikrosekunden: Zwei Sicherungen überschreiben sich nie
    target = source.with_name(f"{source.stem}-sicherung-{datetime.now().astimezone():%Y-%m-%d-%H%M%S-%f}.db")
    with sqlite3.connect(source) as original, sqlite3.connect(target) as copy:
        original.backup(copy)
    original.close()
    copy.close()
    return target


def migrate(engine: Engine) -> Path | None:
    """Führt ausstehende Migrationen aus. Gibt die Sicherung zurück, falls eine nötig war."""
    config = _config()
    scripts = ScriptDirectory.from_config(config)
    head = scripts.get_current_head()
    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
        if current == head:
            return None
        if current is not None and current not in {script.revision for script in scripts.walk_revisions()}:
            # Etwa nach dem Wechsel auf einen älteren Branch. Zurückbauen könnte Daten kosten
            raise UnknownRevisionError(
                f"Die Datenbank hat den Stand {current}, dieser Code kennt nur {head}. Bitte den neueren Code starten "
                "oder eine passende Sicherung einspielen."
            )
        has_data = bool(inspect(connection).get_table_names())

    backup = None
    database = engine.url.database
    if has_data and engine.dialect.name == "sqlite" and database and database != ":memory:":
        backup = backup_sqlite(Path(database))
        logger.info("Datenbank gesichert nach %s", backup)
    with engine.begin() as connection:
        if engine.dialect.name == "sqlite":
            # Der SQLite-Treiber öffnet vor CREATE und ALTER keine Transaktion. Ohne diese Zeile bliebe eine
            # gescheiterte Migration halb stehen und jeder weitere Start scheiterte
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        config.attributes["connection"] = connection
        try:
            command.upgrade(config, "head")
        except Exception:
            logger.exception("Migration gescheitert. Der Stand davor liegt in %s", backup or "(keine Sicherung nötig)")
            raise
    logger.info("Datenbank ist auf dem Stand %s", head)
    return backup
