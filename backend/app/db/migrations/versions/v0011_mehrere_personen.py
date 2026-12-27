"""Ein Dokument kann mehreren Personen gehören, Antworten zu „Familie …“ werden gemerkt (W05)."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"


def upgrade() -> None:
    op.create_table(
        "dokument_gehoert",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("person_id", sa.Integer(), primary_key=True),
    )
    op.create_index("ix_dokument_gehoert_person_id", "dokument_gehoert", ["person_id"])
    # Erst kopieren, dann die alte Spalte entfernen
    op.execute(
        "INSERT INTO dokument_gehoert (upload_id, person_id) "
        "SELECT upload_id, person_id FROM dokument_person WHERE person_id IS NOT NULL"
    )
    op.drop_index("ix_dokument_person_person_id", "dokument_person")
    with op.batch_alter_table("dokument_person") as table:
        table.drop_column("person_id")
    _never_reuse_person_ids()
    op.create_table(
        "gemeinsame_schreibweisen",
        sa.Column("schreibweise", sa.Text(), primary_key=True),
        sa.Column("person_id", sa.Integer(), primary_key=True),
    )


def _never_reuse_person_ids() -> None:
    """SQLite vergibt die höchste Nummer nach dem Löschen sonst neu, und „Zurücknehmen“ träfe einen Fremden."""
    op.create_table(
        "personen_neu",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        sqlite_autoincrement=True,
    )
    op.execute("INSERT INTO personen_neu (id, name, erstellt_am) SELECT id, name, erstellt_am FROM personen")
    op.drop_table("personen")
    op.rename_table("personen_neu", "personen")
    # Auch Nummern überspringen, die nur noch im Verlauf stehen
    op.execute("DELETE FROM sqlite_sequence WHERE name = 'personen'")
    op.execute(
        "INSERT INTO sqlite_sequence (name, seq) SELECT 'personen', max("
        "coalesce((SELECT max(id) FROM personen), 0), "
        "coalesce((SELECT max(json_extract(vorher, '$.person_id')) FROM aenderungsverlauf WHERE feld = 'person'), 0))"
    )
