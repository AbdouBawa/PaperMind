"""Datenzugriff für Einstellungen aus der Oberfläche."""

from sqlalchemy.orm import Session

from app.db.models import AppSetting

MODEL_KEY = "sprachmodell"


class SettingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, key: str) -> str | None:
        row = self._session.get(AppSetting, key)
        return row.value if row else None

    def set(self, key: str, value: str) -> None:
        self._session.merge(AppSetting(key=key, value=value))
        self._session.commit()
