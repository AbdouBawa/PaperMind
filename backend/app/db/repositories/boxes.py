"""Datenzugriff für Kisten (F02)."""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import Box, Upload
from app.places import dump_places, known, next_places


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

    def recount(self, upload: Upload, place: str | None) -> None:
        """Ändert einen Ablageort von Hand und zieht die Zählung nach, ohne Festschreiben.

        Lag das Dokument auf dem letzten Blatt, geht die Zählung zurück. So lässt sich auch ein Tippfehler berichtigen.
        """
        before, after = known(upload.place), known(place)
        upload.place = place
        self._session.flush()
        for box in self.list_all():
            old = max((sheet for number, sheet in before if number == box.number), default=0)
            new = max((sheet for number, sheet in after if number == box.number), default=0)
            if old and old == box.last_sheet:
                stored = self._session.scalars(select(Upload.place).where(Upload.place.is_not(None)))
                sheets = [sheet for text in stored for number, sheet in known(text) if number == box.number]
                box.last_sheet = max(sheets, default=0)
            # Sonst vergäbe die Zählung dieses Blatt später noch einmal
            box.last_sheet = max(box.last_sheet, new)

    def take_sheets(self, pages: int, *, duplex: bool) -> str | None:
        """Vergibt die nächsten Blätter der aktiven Kiste, ohne Festschreiben: Das macht die Annahme mit dem Upload."""
        box = self._session.scalar(select(Box).where(Box.active.is_(True)).limit(1))
        if box is None:
            return None
        places = next_places(box.number, box.last_sheet, pages, duplex=duplex)
        box.last_sheet = places[-1][1]
        return dump_places(places)
