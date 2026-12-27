"""Macht aus erkannten Fristen Aufgaben und gleicht sie bei einer neuen Auswertung ab (F07).

Wiedererkannt wird eine Frist an dem, was die KI damals gelesen hat (``Task.ai_original``), nicht am heutigen Text der
Aufgabe: Den kann ein Mensch geändert haben. Was ein Mensch bearbeitet, abgehakt oder gelöscht hat, bleibt, wie es ist.
"""

import json
from dataclasses import asdict, dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.db.models import Task, TaskSource, Upload
from app.db.repositories.tasks import TaskRepository
from app.features.tasks.recognize import alike, pair_up

MAX_DESCRIPTION = 500


@dataclass(frozen=True)
class FoundDeadline:
    """Eine von der KI erkannte Frist. ``calculation``: Rechenweg bei Fristen wie „innerhalb eines Monats“."""

    description: str
    due_date: date | None
    rule: str | None
    calculation: str | None
    certain: bool

    def doubt(self, today: date) -> str | None:
        """Warum ein Mensch die Frist prüfen soll. ``None``, wenn sie sicher ist."""
        if self.calculation:
            rule = f"„{self.rule}“: " if self.rule else ""
            return f"Berechnet aus {rule}{self.calculation}" if self.due_date else f"{rule}{self.calculation}"
        if self.due_date is None:
            return f"Kein vollständiges Datum im Brief: „{self.rule}“" if self.rule else "Kein Datum im Brief"
        if self.due_date < today:
            return "Das Datum lag beim Auswerten schon in der Vergangenheit"
        return None if self.certain else "Das Datum steht so nicht im gelesenen Text"


class DeadlineTasks:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._tasks = TaskRepository(session)

    def apply(self, upload: Upload, found: list[FoundDeadline], today: date) -> None:
        """Legt Aufgaben an, frischt unberührte auf und entfernt unberührte, die es nicht mehr gibt."""
        existing = self._tasks.from_ai(upload.id)
        pairs = pair_up(existing, found, _similarity)
        for index, deadline in enumerate(found):
            task = pairs.get(index)
            if task is None:
                task = Task(upload_id=upload.id, source=TaskSource.AI.value)
                self._session.add(task)
            elif task.touched:
                continue
            text = deadline.description.strip() or f"Frist aus „{upload.filename}“"
            task.description = text[:MAX_DESCRIPTION]
            task.due_date = deadline.due_date
            task.explanation = deadline.doubt(today)
            task.needs_review = task.explanation is not None
            task.ai_original = json.dumps(asdict(deadline), ensure_ascii=False, default=str)
        kept = {id(task) for task in pairs.values()}
        for task in existing:
            if id(task) not in kept and not task.touched:
                self._tasks.remove_untouched(task)
        self._session.commit()
        # Erst jetzt: Der Import kann währenddessen fertig geworden sein
        self._tasks.link_document(upload.id)


def _similarity(task: Task, found: FoundDeadline) -> float:
    before = json.loads(task.ai_original or "{}")
    text = alike(before.get("description"), found.description)
    same_date = found.due_date is not None and before.get("due_date") == found.due_date.isoformat()
    same_rule = bool(found.rule) and before.get("rule") == found.rule
    return text + (1.0 if same_date or same_rule else 0.0)
