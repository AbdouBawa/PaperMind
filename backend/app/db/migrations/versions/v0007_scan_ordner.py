"""Scan-Ordner: Prüfsumme gegen Duplikate, freiwillige Typwahl, Übergabe an Paperless, Meldungen (F01)."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    with op.batch_alter_table("uploads") as table:
        table.alter_column("gewaehlter_typ", existing_type=sa.String(100), existing_nullable=False, nullable=True)
        table.add_column(sa.Column("pruefsumme", sa.String(64)))
        table.add_column(sa.Column("scan_datei", sa.String(255)))
        table.add_column(sa.Column("uebergabe_seit", sa.DateTime(timezone=True)))
    op.create_index("ix_uploads_pruefsumme", "uploads", ["pruefsumme"])
    op.create_table(
        "scan_meldungen",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dateiname", sa.String(255), nullable=False),
        sa.Column("abgelegt_als", sa.String(255), nullable=False),
        sa.Column("art", sa.String(10), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("upload_id", sa.Integer()),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scan_meldungen_erstellt_am", "scan_meldungen", ["erstellt_am"])
