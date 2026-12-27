"""Anmelden mit einem Passwort für alle, Sitzungen und Sperre nach falschen Versuchen (N04)."""

import hashlib
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import utc_now
from app.db.repositories.logins import LoginRepository
from app.errors import AppError, ValidationError
from app.features.auth.passwords import hash_password, matches

SESSION_LIFETIME = timedelta(days=30)
MIN_LENGTH = 8
MAX_FAILURES = 5
# Fehlversuche, die länger zurückliegen, zählen nicht mehr
FAILURE_WINDOW_SECONDS = 15 * 60
LOCK_SECONDS = 60


class WrongPasswordError(AppError):
    status_code = 401
    code = "wrong_password"


class LoginLockedError(AppError):
    status_code = 429
    code = "login_locked"


class NoPasswordSetError(AppError):
    status_code = 409
    code = "no_password_set"


@dataclass(frozen=True)
class Access:
    """Was für eine Anfrage gilt."""

    password_set: bool
    logged_in: bool


class LoginLock:
    """Zählt falsche Versuche für alle Geräte zusammen: Eine neue Adresse im Netz bringt keine neuen Versuche."""

    def __init__(self, clock: Callable[[], float]) -> None:
        self._clock = clock
        self._failures: list[float] = []
        self._locked_until = 0.0

    def check(self) -> None:
        left = self._locked_until - self._clock()
        if left > 0:
            seconds = int(left) + 1
            raise LoginLockedError(
                f"Zu viele falsche Versuche. Bitte in {seconds} Sekunden noch einmal versuchen.",
                extra={"retry_after_seconds": seconds},
            )

    def failed(self) -> None:
        now = self._clock()
        self._failures = [moment for moment in self._failures if now - moment < FAILURE_WINDOW_SECONDS]
        self._failures.append(now)
        if len(self._failures) >= MAX_FAILURES:
            self._failures.clear()
            self._locked_until = now + LOCK_SECONDS

    def succeeded(self) -> None:
        self._failures.clear()


def _key_hash(key: str, password_hash: str) -> str:
    """Hängt am geltenden Passwort: Nach einem Wechsel passt kein alter Schlüssel mehr."""
    return hashlib.sha256(f"{password_hash}:{key}".encode()).hexdigest()


class AuthService:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        now: Callable[[], datetime] = utc_now,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._session_factory = session_factory
        self._now = now
        self._lock = LoginLock(clock)
        # Versuche laufen nacheinander, sonst umgingen viele gleichzeitige die Sperre
        self._attempts = threading.Lock()

    def access(self, key: str | None) -> Access:
        """Liest jedes Mal die Datenbank: Ein neues Passwort gilt ohne Neustart."""
        with self._session_factory() as session:
            repository = LoginRepository(session)
            password_hash = repository.password_hash()
            if password_hash is None:
                return Access(password_set=False, logged_in=False)
            valid = key is not None and repository.is_valid(_key_hash(key, password_hash), self._now())
            return Access(password_set=True, logged_in=valid)

    def login(self, password: str) -> str:
        """Prüft das Passwort und gibt den Schlüssel der neuen Sitzung zurück."""
        with self._attempts, self._session_factory() as session:
            self._lock.check()
            password_hash = LoginRepository(session).password_hash()
            if password_hash is None:
                raise NoPasswordSetError("Es ist kein Passwort gesetzt, eine Anmeldung ist nicht nötig.")
            if not matches(password, password_hash):
                self._lock.failed()
                raise WrongPasswordError("Das Passwort stimmt nicht.")
            self._lock.succeeded()
            return self._open_session(session, password_hash, SESSION_LIFETIME)

    def open_local_session(self, lifetime: timedelta) -> str | None:
        """Kurze Sitzung für die Startskripte auf diesem Rechner. ``None``, wenn kein Passwort gesetzt ist."""
        with self._session_factory() as session:
            password_hash = LoginRepository(session).password_hash()
            return self._open_session(session, password_hash, lifetime) if password_hash else None

    def logout(self, key: str) -> None:
        with self._session_factory() as session:
            repository = LoginRepository(session)
            password_hash = repository.password_hash()
            if password_hash is not None:
                repository.delete_session(_key_hash(key, password_hash))

    def set_password(self, password: str) -> None:
        if len(password) < MIN_LENGTH:
            raise ValidationError(f"Das Passwort braucht mindestens {MIN_LENGTH} Zeichen.")
        with self._session_factory() as session:
            LoginRepository(session).replace_password(hash_password(password))

    def remove_password(self) -> None:
        with self._session_factory() as session:
            LoginRepository(session).replace_password(None)

    def _open_session(self, session: Session, password_hash: str, lifetime: timedelta) -> str:
        key = secrets.token_urlsafe(32)
        now = self._now()
        LoginRepository(session).add_session(_key_hash(key, password_hash), now, now + lifetime)
        return key
