"""Personen, ihre Schreibweisen und die Zuordnung je Dokument (F14)."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table(
        "personen",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "schreibweisen",
        sa.Column("schreibweise", sa.String(200), primary_key=True),
        sa.Column("person_id", sa.Integer(), nullable=False),
    )
    op.create_index("ix_schreibweisen_person_id", "schreibweisen", ["person_id"])
    op.create_table(
        "dokument_person",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("person_id", sa.Integer()),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("gelesener_name", sa.Text()),
        sa.Column("quelle", sa.String(10), nullable=False),
        sa.Column("geaendert_am", sa.DateTime(timezone=True), nullable=False),
    )
    for column in ("person_id", "status"):
        op.create_index(f"ix_dokument_person_{column}", "dokument_person", [column])
