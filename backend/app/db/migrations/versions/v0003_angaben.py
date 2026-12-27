"""Geltende Angaben, Verlauf zum Zurücknehmen und Warteliste nach Paperless (F06)."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    # Bisher schrieb niemand in den Verlauf. Er zählt jetzt je Upload, weil es Angaben schon vor Paperless gibt
    op.drop_index("ix_aenderungsverlauf_doc_id", "aenderungsverlauf")
    with op.batch_alter_table("aenderungsverlauf") as table:
        table.alter_column("doc_id", new_column_name="upload_id", existing_type=sa.Integer(), existing_nullable=False)
        table.add_column(sa.Column("vorher", sa.Text()))
    op.create_index("ix_aenderungsverlauf_upload_id", "aenderungsverlauf", ["upload_id"])
    with op.batch_alter_table("dokument_person") as table:
        table.add_column(sa.Column("in_paperless", sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table("uploads") as table:
        table.add_column(sa.Column("eigener_titel", sa.String(128)))
    op.create_table(
        "angaben",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("feld", sa.String(50), primary_key=True),
        sa.Column("beschriftung", sa.String(100), nullable=False),
        sa.Column("art", sa.String(10), nullable=False),
        sa.Column("reihenfolge", sa.Integer(), nullable=False),
        sa.Column("wert", sa.Text()),
        sa.Column("vorschlag", sa.Text()),
        sa.Column("konfidenz", sa.Float(), nullable=False),
        sa.Column("fundstelle", sa.String(200)),
        sa.Column("quelle", sa.String(10), nullable=False),
        sa.Column("offen", sa.Boolean(), nullable=False),
        sa.Column("in_paperless", sa.Boolean(), nullable=False),
        sa.Column("geaendert_am", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "paperless_warteliste",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("feld", sa.String(50), primary_key=True),
        sa.Column("eingereiht_am", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fehlertext", sa.Text()),
    )
    op.create_table(
        "paperless_original",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("feld", sa.String(50), primary_key=True),
        sa.Column("wert", sa.Text(), nullable=False),
    )
