"""Datenzugriff für Kisten (F02)."""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import Box
from app.places import dump_places, next_places


class BoxRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Box]:
        return list(self._session.scalars(select(Box).order_by(Box.number)))

    def get(self, number: int) -> Box | None:
        return self._session.get(Box, number)

    def add(self) -> Box:
        """Legt die nächste Kiste an und macht sie aktiv."""
        highest = self._session.scalar(select(func.max(Box.number))) or 0
        box = Box(number=highest + 1, active=False, last_sheet=0)
        self._session.add(box)
        self._session.flush()
        self.activate(box.number)
        return box

    def activate(self, number: int | None) -> None:
        """Höchstens eine Kiste ist aktiv. ``None``: keine, dann bekommt Neues keinen Ablageort."""
        self._session.execute(update(Box).values(active=Box.number == number))
        self._session.commit()

    def take_sheets(self, pages: int, *, duplex: bool) -> str | None:
        """Vergibt die nächsten Blätter der aktiven Kiste, ohne Festschreiben: Das macht die Annahme mit dem Upload."""
        box = self._session.scalar(select(Box).where(Box.active.is_(True)).limit(1))
        if box is None:
            return None
        places = next_places(box.number, box.last_sheet, pages, duplex=duplex)
        box.last_sheet = places[-1][1]
        return dump_places(places)
