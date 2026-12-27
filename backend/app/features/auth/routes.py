"""Anmelden, Abmelden und Stand der Anmeldung. Den Schutz selbst setzt ``app/web/access.py`` durch."""

from typing import Annotated, cast

from fastapi import APIRouter, Cookie, Depends, Request, Response

from app.features.auth.schemas import AuthStatus, LoginRequest
from app.features.auth.service import SESSION_LIFETIME, AuthService
from app.web.access import SESSION_COOKIE

router = APIRouter(prefix="/auth", tags=["Anmeldung"])


def get_auth_service(request: Request) -> AuthService:
    return cast(AuthService, request.app.state.auth_service)


Service = Annotated[AuthService, Depends(get_auth_service)]
SessionKey = Annotated[str | None, Cookie(alias=SESSION_COOKIE, include_in_schema=False)]


@router.get("/status")
def auth_status(service: Service, key: SessionKey = None) -> AuthStatus:
    access = service.access(key)
    return AuthStatus(password_set=access.password_set, logged_in=access.logged_in)


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response, service: Service) -> AuthStatus:
    """Setzt den Schlüssel der Sitzung als Cookie. Nach 5 falschen Versuchen ist das Anmelden 60 Sekunden gesperrt."""
    key = service.login(body.password)
    response.set_cookie(
        SESSION_COOKIE,
        key,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="strict",
        # Im Heimnetz gibt es kein HTTPS, dort würde der Browser den Cookie sonst nie senden
        secure=request.url.scheme == "https",
    )
    return AuthStatus(password_set=True, logged_in=True)


@router.post("/logout", status_code=204)
def logout(response: Response, service: Service, key: SessionKey = None) -> None:
    if key is not None:
        service.logout(key)
    response.delete_cookie(SESSION_COOKIE)
