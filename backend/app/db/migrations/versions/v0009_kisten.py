"""Kisten mit laufender Blattnummer und der Ablageort je Upload (F02)."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    op.create_table(
        "kisten",
        sa.Column("nummer", sa.Integer(), primary_key=True),
        sa.Column("aktiv", sa.Boolean(), nullable=False),
        sa.Column("letztes_blatt", sa.Integer(), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(), nullable=False),
    )
    op.add_column("uploads", sa.Column("ablageort", sa.Text()))
