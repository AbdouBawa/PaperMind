"""Eingang: die eigene Kopie jeder angenommenen Datei, ``<eingang>/<upload_id>/<dateiname>``."""

import os
from pathlib import Path


class Inbox:
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def store(self, upload_id: int, filename: str, content: bytes) -> None:
        """Schreibt erst daneben und benennt dann um: Nach einem Absturz liegt nie eine halbe Datei im Eingang."""
        folder = self._folder / str(upload_id)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / Path(filename).name
        partial = self._folder / f"{upload_id}.teil"
        with partial.open("wb") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        # Kopien einer Annahme, die vor dem Festschreiben abbrach: Ihre Nummer wird dann neu vergeben
        for leftover in folder.iterdir():
            if leftover != target:
                leftover.unlink()
        partial.replace(target)

    def file(self, upload_id: int) -> Path | None:
        return next(iter(sorted((self._folder / str(upload_id)).glob("*"))), None)
