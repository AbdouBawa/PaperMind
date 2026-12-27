"""Passwort und angemeldete Geräte (N04)."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.create_table(
        "passwort",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("hash", sa.Text(), nullable=False),
        sa.Column("gesetzt_am", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "sitzungen",
        sa.Column("schluessel_hash", sa.String(64), primary_key=True),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        sa.Column("gueltig_bis", sa.DateTime(timezone=True), nullable=False),
    )
