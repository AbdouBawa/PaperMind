"""Aufbau am Ende von Meilenstein 2.

``if_not_exists``: Eine Datenbank von vor den Migrationen hat diese Tabellen schon. Sie bleiben, wie sie sind,
nur Fehlendes kommt dazu.
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "uploads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dateiname", sa.String(255), nullable=False),
        sa.Column("gewaehlter_typ", sa.String(100), nullable=False),
        sa.Column("paperless_task_id", sa.String(64)),
        sa.Column("paperless_doc_id", sa.Integer()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("fehlertext", sa.Text()),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    for column in ("erstellt_am", "paperless_task_id", "status"):
        op.create_index(f"ix_uploads_{column}", "uploads", [column], if_not_exists=True)

    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("paperless_doc_id", sa.Integer()),
        sa.Column("beschreibung", sa.Text(), nullable=False),
        sa.Column("faellig_am", sa.Date()),
        sa.Column("prioritaet", sa.String(10), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("quelle", sa.String(10), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    for column in ("faellig_am", "paperless_doc_id", "status"):
        op.create_index(f"ix_tasks_{column}", "tasks", [column], if_not_exists=True)

    op.create_table(
        "aenderungsverlauf",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("doc_id", sa.Integer(), nullable=False),
        sa.Column("feld", sa.String(50), nullable=False),
        sa.Column("alter_wert", sa.Text()),
        sa.Column("neuer_wert", sa.Text()),
        sa.Column("quelle", sa.String(10), nullable=False),
        sa.Column("zeitpunkt", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_aenderungsverlauf_doc_id", "aenderungsverlauf", ["doc_id"], if_not_exists=True)

    op.create_table(
        "chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("upload_id", sa.Integer(), nullable=False),
        sa.Column("laufende_nummer", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("einbettungstext", sa.Text(), nullable=False),
        sa.Column("ueberschriften", sa.Text(), nullable=False),
        sa.Column("seiten", sa.Text(), nullable=False),
        sa.Column("rahmen", sa.Text(), nullable=False),
        sa.Column("ist_kontakt", sa.Boolean(), nullable=False),
        sa.Column("vektor", sa.LargeBinary(), nullable=False),
        sa.Column("modell", sa.String(100), nullable=False),
        sa.Column("erstellt_am", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_chunks_upload_id", "chunks", ["upload_id"], if_not_exists=True)

    op.create_table(
        "lesestand",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("seiten", sa.Integer()),
        sa.Column("abschnitte", sa.Integer()),
        sa.Column("sekunden", sa.Float()),
        sa.Column("fehlertext", sa.Text()),
        sa.Column("geaendert_am", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_lesestand_status", "lesestand", ["status"], if_not_exists=True)

    op.create_table(
        "extraktion",
        sa.Column("upload_id", sa.Integer(), primary_key=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("ki_typ", sa.String(100)),
        sa.Column("ergebnis", sa.Text()),
        sa.Column("modell", sa.String(100)),
        sa.Column("sekunden", sa.Float()),
        sa.Column("fehlertext", sa.Text()),
        sa.Column("geaendert_am", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )

    if op.get_bind().dialect.name == "sqlite":
        # Stichwortindex für die Suche. ``rowid`` ist die ID aus ``chunks``. Umlaute werden gefaltet.
        op.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5("
            "embed_text, tokenize='unicode61 remove_diacritics 2')"
        )
