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
    op.create_table(
        "gemeinsame_schreibweisen",
        sa.Column("schreibweise", sa.Text(), primary_key=True),
        sa.Column("person_id", sa.Integer(), primary_key=True),
    )
