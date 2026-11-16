"""Aufgaben: in Meilenstein 1 manuell angelegt, später auch von der KI vorgeschlagen."""

from datetime import date

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_task_repository
from app.db.models import Task, TaskSource, TaskStatus
from app.db.repositories import TaskRepository
from app.errors import NotFoundError, ValidationError
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(tags=["Aufgaben"])


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    status: TaskStatus | None = Query(None, description="offen oder erledigt"),
    due_before: date | None = Query(None, description="Nur Aufgaben mit Fälligkeit vor diesem Tag"),
    doc_id: int | None = Query(None, description="Nur Aufgaben zu diesem Dokument"),
    tasks: TaskRepository = Depends(get_task_repository),
) -> list[Task]:
    """Aufgaben nach Fälligkeit sortiert, Aufgaben ohne Frist am Ende."""
    return tasks.list(
        status=status.value if status else None, due_before=due_before, paperless_doc_id=doc_id
    )


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(new_task: TaskCreate, tasks: TaskRepository = Depends(get_task_repository)) -> Task:
    return tasks.create(
        description=new_task.description,
        due_date=new_task.due_date,
        priority=new_task.priority.value,
        paperless_doc_id=new_task.paperless_doc_id,
        # Über die API entstehen in Meilenstein 1 nur manuelle Aufgaben
        source=TaskSource.MANUAL.value,
    )


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int, update: TaskUpdate, tasks: TaskRepository = Depends(get_task_repository)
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
    return tasks.save(task)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, tasks: TaskRepository = Depends(get_task_repository)) -> Response:
    tasks.delete(_load(tasks, task_id))
    return Response(status_code=204)


def _load(tasks: TaskRepository, task_id: int) -> Task:
    task = tasks.get(task_id)
    if task is None:
        raise NotFoundError(f"Aufgabe {task_id} gibt es nicht.")
    return task
