"""Datenzugriff für Aufgaben."""

from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.db.models import Task, TaskStatus


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields: Any) -> Task:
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
        return self._count(Task.status == TaskStatus.OPEN.value, Task.due_date.is_not(None), Task.due_date < day)

    def count_open_due_between(self, first_day: date, last_day: date) -> int:
        """Offene Aufgaben mit Fälligkeit von ``first_day`` bis einschließlich ``last_day``."""
        return self._count(
            Task.status == TaskStatus.OPEN.value,
            Task.due_date.is_not(None),
            Task.due_date >= first_day,
            Task.due_date <= last_day,
        )

    def _count(self, *conditions: ColumnElement[bool]) -> int:
        query = select(func.count()).select_from(Task).where(*conditions)
        return self._session.scalar(query) or 0
