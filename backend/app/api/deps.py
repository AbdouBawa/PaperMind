"""Gemeinsame Abhängigkeiten der API-Endpunkte (FastAPI ``Depends``)."""

from fastapi import Request

from app.config import Settings
from app.services.paperless import PaperlessClient


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_paperless(request: Request) -> PaperlessClient:
    return request.app.state.paperless
