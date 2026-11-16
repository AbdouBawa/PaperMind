"""Gemeinsame Test-Bausteine.

Paperless wird in allen Tests mit ``respx`` simuliert. Es geht keine einzige
Anfrage an eine echte Instanz, und die Datenbank liegt nur im Arbeitsspeicher.
"""

import pytest
import respx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

PAPERLESS_URL = "http://paperless.test"
TEST_TOKEN = "test-token-nur-fuer-tests"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        paperless_url=PAPERLESS_URL,
        paperless_api_token=TEST_TOKEN,
        database_url="sqlite://",
        max_upload_mb=1,
    )


@pytest.fixture
def paperless_mock():
    """Simulierte Paperless-Instanz. Nicht vorbereitete Anfragen lassen den Test scheitern."""
    with respx.mock(base_url=PAPERLESS_URL, assert_all_called=False) as router:
        yield router


@pytest.fixture
def client(settings, paperless_mock):
    """Test-Client mit laufendem Lebenszyklus (Start- und Stopp-Logik der App)."""
    with TestClient(create_app(settings)) as test_client:
        yield test_client
