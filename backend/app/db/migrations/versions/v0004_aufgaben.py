"""Aufgaben aus Fristen: Herkunft, Markierung „bitte prüfen“ und Gelöschtes merken (F07)."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    with op.batch_alter_table("tasks") as table:
        table.add_column(sa.Column("upload_id", sa.Integer()))
        table.add_column(sa.Column("bitte_pruefen", sa.Boolean(), nullable=False, server_default=sa.false()))
        table.add_column(sa.Column("rechenweg", sa.Text()))
        table.add_column(sa.Column("ki_original", sa.Text()))
        table.add_column(sa.Column("bearbeitet", sa.Boolean(), nullable=False, server_default=sa.false()))
        table.add_column(sa.Column("geloescht_am", sa.DateTime(timezone=True)))
    with op.batch_alter_table("extraktion") as table:
        # Schon ausgewertete Dokumente bekommen ihre Aufgaben beim Start einmal nachgetragen
        table.add_column(sa.Column("aufgaben_angelegt", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_tasks_upload_id", "tasks", ["upload_id"])
