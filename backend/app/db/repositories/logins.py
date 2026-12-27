"""Datenzugriff für das Passwort und die angemeldeten Geräte."""

from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.models import LoginPassword, LoginSession

# Es gibt genau ein Passwort, also genau eine Zeile
PASSWORD_ROW = 1


class LoginRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def password_hash(self) -> str | None:
        row = self._session.get(LoginPassword, PASSWORD_ROW)
        return row.hash if row else None

    def replace_password(self, password_hash: str | None) -> None:
        """Setzt oder entfernt (``None``) das Passwort und beendet alle Sitzungen, in einer Transaktion."""
        self._session.execute(delete(LoginSession))
        self._session.execute(delete(LoginPassword))
        if password_hash is not None:
            self._session.add(LoginPassword(id=PASSWORD_ROW, hash=password_hash))
        self._session.commit()

    def add_session(self, key_hash: str, now: datetime, expires_at: datetime) -> None:
        """Merkt sich die Sitzung und räumt abgelaufene weg."""
        self._session.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
        self._session.add(LoginSession(key_hash=key_hash, created_at=now, expires_at=expires_at))
        self._session.commit()

    def is_valid(self, key_hash: str, now: datetime) -> bool:
        row = self._session.get(LoginSession, key_hash)
        return row is not None and row.expires_at > now

    def delete_session(self, key_hash: str) -> None:
        self._session.execute(delete(LoginSession).where(LoginSession.key_hash == key_hash))
        self._session.commit()
