"""Termine und der Schlüssel für den Abo-Link des Kalenders (W02)."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.create_table(
        "termine",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("titel", sa.Text(), nullable=False),
        sa.Column("tag", sa.Date(), nullable=False),
        sa.Column("beginn", sa.String(5)),
        sa.Column("ende", sa.String(5)),
        sa.Column("ort", sa.Text()),
        sa.Column("notiz", sa.Text()),
        sa.Column("quelle", sa.String(10), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paperless_doc_id", sa.Integer()),
        sa.Column("upload_id", sa.Integer()),
        sa.Column("bitte_pruefen", sa.Boolean(), nullable=False),
        sa.Column("grund", sa.Text()),
        sa.Column("ki_original", sa.Text()),
        sa.Column("bearbeitet", sa.Boolean(), nullable=False),
        sa.Column("geloescht_am", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_termine_tag", "termine", ["tag"])
    op.create_index("ix_termine_upload_id", "termine", ["upload_id"])
    op.create_table(
        "kalender_abo",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("schluessel", sa.String(64), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
    )
