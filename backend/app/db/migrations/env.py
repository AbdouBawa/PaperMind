"""Von Alembic ausgeführt. Die Verbindung kommt immer von ``app.db.migrate``, nie aus einer eigenen Einstellung."""

from alembic import context

from app.db.models import Base

context.configure(
    connection=context.config.attributes["connection"],
    target_metadata=Base.metadata,
    # SQLite kann Spalten nicht direkt ändern: Alembic baut die Tabelle dann neu und kopiert die Zeilen
    render_as_batch=True,
)
with context.begin_transaction():
    context.run_migrations()
