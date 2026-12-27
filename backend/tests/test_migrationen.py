"""Migrationen: Daten bleiben, vorher entsteht eine Sicherung, Modelle und Aufbau passen zusammen."""

import sqlite3

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import text

from app.db.migrate import UnknownRevisionError, _config, migrate
from app.db.models import Base
from app.db.repositories.persons import PersonRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.features.records.service import RecordService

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


def test_zuordnungen_ueberstehen_die_umstellung_auf_mehrere_personen(tmp_path):
    """Gefüllte Datenbank von vor W05: Personen, Status und Verlauf bleiben, auch Zurücknehmen geht noch."""
    engine = create_db_engine(f"sqlite:///{tmp_path / 'alt.db'}")
    config = _config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        # Der Schritt davor, egal wie er heißt
        command.upgrade(config, ScriptDirectory.from_config(config).get_revision("0011").down_revision)
        for statement in BEFORE_W05.split(";"):
            connection.execute(text(statement))

    assert migrate(engine) is not None

    with create_session_factory(engine)() as session:
        persons = PersonRepository(session)
        assert {i: [p.name for p in owners] for i, owners in persons.owners_by_upload(None).items()} == {
            1: ["Erika Mustermann"],
            2: ["Max Mustermann"],
        }
        links = [persons.link(upload_id) for upload_id in (1, 2, 3)]
        assert [(link.status, link.source, link.mirrored, link.read_name) for link in links] == [
            ("zugeordnet", "ki", True, "Frau Erika Mustermann"),
            ("zugeordnet", "mensch", True, "Erika Mustermann"),
            ("unklar", "ki", False, "Familie Mustermann"),
        ]
        assert persons.spellings() == {"erika mustermann": 1, "max mustermann": 2}
        assert persons.document_counts() == {1: 1, 2: 1}
        # Nummer 9 gehörte einer gelöschten Person, die nur noch im Verlauf steht
        assert persons.create("Karl Beispiel", set()).id == 10
        # Der Verlauf von damals nennt genau eine Person
        assert RecordService(session).undo(5) == 2
        assert [person.name for person in persons.owners(2)] == ["Erika Mustermann"]
        # Und der allererste Eintrag gar keine
        assert RecordService(session).undo(4) == 1
        assert persons.owners(1) == []


# Alles, was vor W05 in diesen Spalten stand. Zeiten und Namen sind erfunden
BEFORE_W05 = """INSERT INTO uploads (id, dateiname, status, erstellt_am) VALUES
    (1, 'a.pdf', 'fertig', '2026-12-01 10:00:00'), (2, 'b.pdf', 'fertig', '2026-12-01 10:00:00'),
    (3, 'c.pdf', 'fertig', '2026-12-01 10:00:00');
INSERT INTO personen (id, name, erstellt_am) VALUES
    (1, 'Erika Mustermann', '2026-12-01 10:00:00'), (2, 'Max Mustermann', '2026-12-01 10:00:00');
INSERT INTO schreibweisen (schreibweise, person_id) VALUES ('erika mustermann', 1), ('max mustermann', 2);
INSERT INTO dokument_person (upload_id, person_id, status, gelesener_name, quelle, in_paperless, geaendert_am) VALUES
    (1, 1, 'zugeordnet', 'Frau Erika Mustermann', 'ki', 1, '2026-12-01 10:00:00'),
    (2, 2, 'zugeordnet', 'Erika Mustermann', 'mensch', 1, '2026-12-01 10:00:00'),
    (3, NULL, 'unklar', 'Familie Mustermann', 'ki', 0, '2026-12-01 10:00:00');
INSERT INTO aenderungsverlauf (id, upload_id, feld, alter_wert, neuer_wert, quelle, zeitpunkt, vorher) VALUES
    (4, 1, 'person', NULL, 'Erika Mustermann', 'ki', '2026-12-01 10:00:00',
     '{"person_id"\\: null, "status"\\: "ohne_angabe", "source"\\: "ki", "mirrored"\\: false}'),
    (5, 2, 'person', 'Erika Mustermann', 'Max Mustermann', 'mensch', '2026-12-01 10:00:00',
     '{"person_id"\\: 1, "status"\\: "zugeordnet", "source"\\: "ki", "mirrored"\\: false}'),
    (6, 3, 'person', 'Lena Beispiel', NULL, 'mensch', '2026-12-01 10:00:00',
     '{"person_id"\\: 9, "status"\\: "zugeordnet", "source"\\: "ki", "mirrored"\\: false}')"""
