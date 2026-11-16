"""Datenzugriff für Uploads und Aufgaben.

Die Endpunkte sprechen nur mit diesen Klassen und kennen kein SQL. Dadurch lässt
sich das Datenbanksystem später wechseln, ohne die API anzufassen.
"""

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Task, TaskStatus, Upload, UploadStatus


class UploadRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, filename: str, chosen_type: str) -> Upload:
        upload = Upload(filename=filename, chosen_type=chosen_type)
        self._session.add(upload)
        self._session.commit()
        return upload

    def get(self, upload_id: int) -> Upload | None:
        return self._session.get(Upload, upload_id)

    def list_recent(self, limit: int) -> list[Upload]:
        query = select(Upload).order_by(Upload.created_at.desc(), Upload.id.desc()).limit(limit)
        return list(self._session.scalars(query))

    def save(self, upload: Upload) -> Upload:
        self._session.add(upload)
        self._session.commit()
        return upload

    def count_since(self, since: datetime) -> int:
        query = select(func.count()).select_from(Upload).where(Upload.created_at >= since)
        return self._session.scalar(query) or 0

    def count_open(self) -> int:
        query = (
            select(func.count())
            .select_from(Upload)
            .where(Upload.status == UploadStatus.PROCESSING.value)
        )
        return self._session.scalar(query) or 0


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields) -> Task:
        task = Task(**fields)
        self._session.add(task)
        self._session.commit()
        return task

    def get(self, task_id: int) -> Task | None:
        return self._session.get(Task, task_id)

    def list(
        self,
        *,
        status: str | None = None,
        due_before: date | None = None,
        paperless_doc_id: int | None = None,
    ) -> list[Task]:
        """Aufgaben nach Fälligkeit, Aufgaben ohne Datum zuletzt."""
        query = select(Task)
        if status is not None:
            query = query.where(Task.status == status)
        if due_before is not None:
            query = query.where(Task.due_date.is_not(None), Task.due_date < due_before)
        if paperless_doc_id is not None:
            query = query.where(Task.paperless_doc_id == paperless_doc_id)
        query = query.order_by(Task.due_date.is_(None), Task.due_date, Task.id)
        return list(self._session.scalars(query))

    def save(self, task: Task) -> Task:
        self._session.add(task)
        self._session.commit()
        return task

    def delete(self, task: Task) -> None:
        self._session.delete(task)
        self._session.commit()

    def count_done(self) -> int:
        return self._count(Task.status == TaskStatus.DONE.value)

    def count_open(self) -> int:
        return self._count(Task.status == TaskStatus.OPEN.value)

    def count_open_due_before(self, day: date) -> int:
        return self._count(
            Task.status == TaskStatus.OPEN.value, Task.due_date.is_not(None), Task.due_date < day
        )

    def count_open_due_between(self, first_day: date, last_day: date) -> int:
        """Offene Aufgaben mit Fälligkeit von ``first_day`` bis einschließlich ``last_day``."""
        return self._count(
            Task.status == TaskStatus.OPEN.value,
            Task.due_date.is_not(None),
            Task.due_date >= first_day,
            Task.due_date <= last_day,
        )

    def _count(self, *conditions) -> int:
        query = select(func.count()).select_from(Task).where(*conditions)
        return self._session.scalar(query) or 0
