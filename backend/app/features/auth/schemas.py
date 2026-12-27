"""Formate der Anmeldung."""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=1000)


class AuthStatus(BaseModel):
    """Ohne gesetztes Passwort ist keine Anmeldung nötig."""

    password_set: bool
    logged_in: bool
