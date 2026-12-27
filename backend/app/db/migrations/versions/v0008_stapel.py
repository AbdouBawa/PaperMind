"""Stapel trennen: gelesener Stapel, vorgeschlagene Trennungen, Herkunft der Dokumente (F04)."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.add_column("uploads", sa.Column("stapel_id", sa.Integer()))
    op.add_column("uploads", sa.Column("stapel_seiten", sa.Text()))
    op.create_index("ix_uploads_stapel_id", "uploads", ["stapel_id"])
    op.create_table(
        "stapel",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("seiten", sa.Integer(), nullable=False),
        sa.Column("gelesen", sa.Text()),
        sa.Column("trennungen", sa.Text(), nullable=False),
        sa.Column("leere_seiten", sa.Text(), nullable=False),
    )
