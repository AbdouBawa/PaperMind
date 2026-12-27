"""Datenzugriff für Kisten (F02)."""

from collections import Counter

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import Box, Upload, UploadStatus
from app.places import dump_places, known, next_places, without_box

# Ihr Papier zählt bei den Dokumenten, die daraus entstanden sind
NOT_COUNTED = (UploadStatus.SPLIT.value, UploadStatus.REPLACED.value)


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

    def document_counts(self) -> Counter[int]:
        """Wie viele Dokumente in jeder Kiste liegen."""
        stored = self._session.scalars(
            select(Upload.place).where(Upload.place.is_not(None), Upload.status.not_in(NOT_COUNTED))
        )
        return Counter(number for text in stored for number in {number for number, _ in known(text)})

    def delete(self, box: Box) -> None:
        """Löscht die Kiste und ihren Ablageort an allen Uploads, auch an geteilten: Die Nummer wird wieder frei.

        War sie aktiv, wird die Kiste davor wieder gefüllt. So lässt sich ein versehentliches „Neue Kiste“ zurücknehmen.
        """
        number, active = box.number, box.active
        for upload in self._session.scalars(select(Upload).where(Upload.place.is_not(None))):
            upload.place = without_box(upload.place, number)
        self._session.delete(box)
        self._session.flush()
        if active:
            self.activate(self._session.scalar(select(func.max(Box.number)).where(Box.number < number)))
        self._session.commit()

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
