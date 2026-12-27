"""Einstellungen aus der Oberfläche, zuerst das gewählte Sprachmodell."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.create_table(
        "einstellungen",
        sa.Column("schluessel", sa.String(50), primary_key=True),
        sa.Column("wert", sa.Text(), nullable=False),
    )
