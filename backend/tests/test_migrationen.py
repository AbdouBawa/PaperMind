"""Migrationen: Daten bleiben, vorher entsteht eine Sicherung, Modelle und Aufbau passen zusammen."""

import sqlite3

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import text

from app.db.migrate import UnknownRevisionError, migrate
from app.db.models import Base
from app.db.session import create_db_engine, init_db

# So legte ``create_all`` die Tabelle vor den Migrationen an
OLD_UPLOADS = """CREATE TABLE uploads (id INTEGER NOT NULL, dateiname VARCHAR(255) NOT NULL,
    gewaehlter_typ VARCHAR(100) NOT NULL, paperless_task_id VARCHAR(64), paperless_doc_id INTEGER,
    status VARCHAR(20) NOT NULL, fehlertext TEXT, erstellt_am DATETIME NOT NULL, PRIMARY KEY (id))"""


@pytest.fixture
def old_database(tmp_path):
    """Datei von vor den Migrationen: eine Tabelle mit einer Zeile, ohne ``alembic_version``."""
    path = tmp_path / "papermind.db"
    with sqlite3.connect(path) as connection:
        connection.execute(OLD_UPLOADS)
        connection.execute(
            "INSERT INTO uploads VALUES (7, 'alt.pdf', 'Rechnung', NULL, 5, 'fertig', NULL, '2026-11-20 10:00:00')"
        )
    connection.close()
    return path


def test_modelle_und_migrationen_ergeben_denselben_aufbau():
    engine = create_db_engine("sqlite://")
    init_db(engine)
    with engine.connect() as connection:
        context = MigrationContext.configure(
            connection,
            opts={
                "target_metadata": Base.metadata,
                "compare_type": True,
                # Der Stichwortindex steht nicht in den Modellen
                "include_name": lambda name, kind, _: kind != "table" or not name.startswith("chunk_fts"),
            },
        )
        assert compare_metadata(context, Base.metadata) == []


def test_alte_datenbank_behaelt_daten_und_wird_vorher_gesichert(old_database):
    engine = create_db_engine(f"sqlite:///{old_database}")
    backup = migrate(engine)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT id, dateiname FROM uploads")).all() == [(7, "alt.pdf")]
        assert connection.execute(text("SELECT count(*) FROM chunk_fts")).scalar() == 0
    assert backup is not None
    with sqlite3.connect(backup) as copy:
        assert copy.execute("SELECT dateiname FROM uploads").fetchall() == [("alt.pdf",)]
        assert copy.execute("SELECT count(*) FROM sqlite_master WHERE name = 'alembic_version'").fetchone() == (0,)
    copy.close()


def test_aktuelle_und_leere_datenbank_brauchen_keine_sicherung(tmp_path):
    engine = create_db_engine(f"sqlite:///{tmp_path / 'neu.db'}")
    assert migrate(engine) is None
    assert migrate(engine) is None
    assert [path.name for path in tmp_path.iterdir()] == ["neu.db"]


def test_gescheiterte_migration_hinterlaesst_nichts(tmp_path, monkeypatch):
    """Sonst bliebe der halbe Aufbau stehen, und auch die reparierte Migration scheiterte an „gibt es schon“."""
    engine = create_db_engine(f"sqlite:///{tmp_path / 'neu.db'}")

    def broken(config, _revision):
        connection = config.attributes["connection"]
        connection.execute(text("CREATE TABLE halb (id INTEGER)"))
        connection.execute(text("INSERT INTO halb VALUES (1)"))
        raise RuntimeError("kaputt")

    monkeypatch.setattr("app.db.migrate.command.upgrade", broken)
    with pytest.raises(RuntimeError, match="kaputt"):
        migrate(engine)
    monkeypatch.undo()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM sqlite_master")).scalar() == 0
    migrate(engine)


def test_neuere_datenbank_wird_abgelehnt_ohne_sicherung(tmp_path):
    engine = create_db_engine(f"sqlite:///{tmp_path / 'neu.db'}")
    migrate(engine)
    with engine.begin() as connection:
        connection.execute(text("UPDATE alembic_version SET version_num = '9999'"))
    with pytest.raises(UnknownRevisionError):
        migrate(engine)
    assert [path.name for path in tmp_path.iterdir()] == ["neu.db"]
