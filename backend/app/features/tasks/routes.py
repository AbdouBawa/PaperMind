"""Aufgaben: von Hand angelegt oder aus einer erkannten Frist entstanden (``deadlines.py``)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.db.models import Task, TaskSource, TaskStatus
from app.db.repositories.tasks import TaskRepository
from app.errors import NotFoundError, ValidationError
from app.features.tasks.schemas import TaskCreate, TaskOut, TaskUpdate
from app.web.deps import get_task_repository

router = APIRouter(tags=["Aufgaben"])


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    tasks: Annotated[TaskRepository, Depends(get_task_repository)],
    status: Annotated[TaskStatus | None, Query(description="offen oder erledigt")] = None,
    due_before: Annotated[date | None, Query(description="Nur Aufgaben mit Fälligkeit vor diesem Tag")] = None,
    doc_id: Annotated[int | None, Query(description="Nur Aufgaben zu diesem Dokument")] = None,
    upload_id: Annotated[int | None, Query(description="Nur Fristen aus diesem Upload")] = None,
) -> list[Task]:
    """Aufgaben nach Fälligkeit sortiert, Aufgaben ohne Frist am Ende."""
    return tasks.list(
        status=status.value if status else None, due_before=due_before, paperless_doc_id=doc_id, upload_id=upload_id
    )


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(new_task: TaskCreate, tasks: Annotated[TaskRepository, Depends(get_task_repository)]) -> Task:
    return tasks.create(
        description=new_task.description,
        due_date=new_task.due_date,
        priority=new_task.priority.value,
        paperless_doc_id=new_task.paperless_doc_id,
        source=TaskSource.MANUAL.value,
    )


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int, update: TaskUpdate, tasks: Annotated[TaskRepository, Depends(get_task_repository)]
) -> Task:
    task = _load(tasks, task_id)
    sent = update.model_fields_set
    if not sent:
        raise ValidationError("Keine Änderung angegeben.")
    if "description" in sent:
        if update.description is None:
            raise ValidationError("Die Beschreibung darf nicht leer sein.")
        task.description = update.description
    if "due_date" in sent:
        task.due_date = update.due_date
    if "priority" in sent and update.priority is not None:
        task.priority = update.priority.value
    if "status" in sent and update.status is not None:
        task.status = update.status.value
    task.touched = True
    if sent - {"status"}:
        task.needs_review = False
    return tasks.save(task)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, tasks: Annotated[TaskRepository, Depends(get_task_repository)]) -> Response:
    tasks.delete(_load(tasks, task_id))
    return Response(status_code=204)


def _load(tasks: TaskRepository, task_id: int) -> Task:
    task = tasks.get(task_id)
    if task is None:
        raise NotFoundError(f"Aufgabe {task_id} gibt es nicht.")
    return task
