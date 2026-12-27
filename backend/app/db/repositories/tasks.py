"""Datenzugriff für Aufgaben."""

from collections.abc import Iterable
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, delete, func, select, update
from sqlalchemy.orm import Session

from app.db.models import Task, TaskSource, TaskStatus, Upload, utc_now
from app.places import place_text

# „Diese Woche“ heißt überall: heute und die sechs folgenden Tage
WEEK_DAYS = 7


class TaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **fields: Any) -> Task:
        task = Task(**fields)
        self._session.add(task)
        self._session.commit()
        return task

    def get(self, task_id: int) -> Task | None:
        task = self._session.get(Task, task_id)
        return None if task is None or task.deleted_at is not None else task

    def from_ai(self, upload_id: int) -> list[Task]:
        """Alle Aufgaben aus den Fristen eines Uploads, auch gelöschte."""
        return list(self._session.scalars(select(Task).where(Task.upload_id == upload_id).order_by(Task.id)))

    def list(
        self,
        *,
        status: str | None = None,
        due_before: date | None = None,
        paperless_doc_id: int | None = None,
        upload_id: int | None = None,
    ) -> list[Task]:
        """Aufgaben nach Fälligkeit, Aufgaben ohne Datum zuletzt."""
        query = select(Task).where(Task.deleted_at.is_(None))
        if status is not None:
            query = query.where(Task.status == status)
        if due_before is not None:
            query = query.where(Task.due_date.is_not(None), Task.due_date < due_before)
        if paperless_doc_id is not None:
            query = query.where(Task.paperless_doc_id == paperless_doc_id)
        if upload_id is not None:
            query = query.where(Task.upload_id == upload_id)
        query = query.order_by(Task.due_date.is_(None), Task.due_date, Task.id)
        return list(self._session.scalars(query))

    def places(self, tasks: Iterable[Task]) -> dict[int, str]:
        """Ablageort des Papiers je Aufgabe, über den Upload oder das verknüpfte Dokument."""
        stored = self._session.execute(
            select(Upload.id, Upload.paperless_doc_id, Upload.place)
            .where(Upload.place.is_not(None))
            .order_by(Upload.id)
        ).all()
        by_upload = {upload_id: place for upload_id, _, place in stored}
        by_document = {document_id: place for _, document_id, place in stored if document_id is not None}
        found = {}
        for task in tasks:
            place = by_upload.get(task.upload_id or 0) or by_document.get(task.paperless_doc_id or 0)
            if text := place_text(place):
                found[task.id] = text
        return found

    def save(self, task: Task) -> Task:
        self._session.add(task)
        self._session.commit()
        return task

    def delete(self, task: Task) -> None:
        """Von der KI Angelegtes wird nur versteckt, damit es bei einer neuen Auswertung nicht wiederkommt."""
        if task.source == TaskSource.AI.value:
            task.deleted_at, task.touched = utc_now(), True
        else:
            self._session.delete(task)
        self._session.commit()

    def link_document(self, upload_id: int) -> None:
        """Trägt das Paperless-Dokument nach, sobald der Import fertig ist."""
        document = select(Upload.paperless_doc_id).where(Upload.id == upload_id).scalar_subquery()
        self._session.execute(update(Task).where(Task.upload_id == upload_id).values(paperless_doc_id=document))
        self._session.commit()

    def remove_untouched(self, task: Task) -> None:
        """Entfernt eine KI-Aufgabe, außer ein Mensch hat sie in diesem Augenblick doch noch angefasst."""
        self._session.execute(delete(Task).where(Task.id == task.id, Task.touched.is_(False)))

    def forget_upload(self, upload_id: int) -> None:
        """Paperless hat die Datei abgelehnt: Aufgaben daraus entfallen, außer ein Mensch hat sie angefasst."""
        self._session.execute(delete(Task).where(Task.upload_id == upload_id, Task.touched.is_(False)))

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
        query = select(func.count()).select_from(Task).where(Task.deleted_at.is_(None), *conditions)
        return self._session.scalar(query) or 0
