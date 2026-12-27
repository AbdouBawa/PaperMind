"""Gemeinsame Test-Bausteine.

Paperless wird in allen Tests mit ``respx`` simuliert. Es geht keine einzige
Anfrage an eine echte Instanz, und die Datenbank liegt nur im Arbeitsspeicher.
"""

from functools import partialmethod

import pytest
import respx
from fastapi.testclient import TestClient

from app.config import Settings
from app.db.models import ExtractionStatus
from app.db.repositories.extractions import ExtractionRepository
from app.db.repositories.uploads import UploadRepository
from app.db.session import create_db_engine, create_session_factory, init_db
from app.document_types import DOCUMENT_TYPES
from app.features.persons.service import PersonService
from app.features.search.service import SearchService
from app.main import create_app

PAPERLESS_URL = "http://paperless.test"
TEST_TOKEN = "test-token-nur-fuer-tests"

# So tun, als gäbe es alle PaperMind-Typen in Paperless schon (IDs 101 bis 112)
TYPE_IDS = {name: 101 + index for index, name in enumerate(DOCUMENT_TYPES)}


def paginated(results: list) -> dict:
    """Antwort im Listenformat von Paperless."""
    return {"count": len(results), "next": None, "previous": None, "results": results}


def existing_types_payload() -> dict:
    return paginated([{"id": type_id, "name": name} for name, type_id in TYPE_IDS.items()])


@pytest.fixture(autouse=True)
def local_test_client(monkeypatch):
    """Ohne Passwort antwortet das Backend nur diesem Rechner, also kommen die Test-Anfragen von dort."""
    monkeypatch.setattr(
        TestClient,
        "__init__",
        partialmethod(TestClient.__init__, base_url="http://127.0.0.1", client=("127.0.0.1", 50000)),
    )


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        paperless_url=PAPERLESS_URL,
        paperless_api_token=TEST_TOKEN,
        database_url="sqlite://",
        max_upload_mb=1,
        # Keine echten Modelle in Tests: kein Reranker, kein Lesen nach dem Upload
        reranker_model="",
        read_after_upload=False,
        inbox_dir=tmp_path / "eingang",
        # Tests rufen den Durchgang selbst auf
        paperless_sync=False,
    )


@pytest.fixture
def paperless_mock():
    """Simulierte Paperless-Instanz. Nicht vorbereitete Anfragen lassen den Test scheitern."""
    with respx.mock(base_url=PAPERLESS_URL, assert_all_called=False) as router:
        yield router


@pytest.fixture
def client(settings, paperless_mock):
    """Test-Client mit laufendem Lebenszyklus. Beim Start sind alle Typen schon vorhanden."""
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def search_client(settings, paperless_mock):
    """Test-Client mit unechtem Embedder (kein Modell). ``app.state.search_service`` zum Indexieren nutzen."""
    from tests.test_search_service import FakeEmbedder

    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    with TestClient(create_app(settings, embedder=FakeEmbedder())) as test_client:
        yield test_client


@pytest.fixture
def parts(tmp_path):
    """Leere Datenbank im Speicher, Suchdienst mit unechtem Embedder und ein Ordner als Eingang."""
    from tests.test_search_service import FakeEmbedder

    engine = create_db_engine("sqlite://")
    init_db(engine)
    factory = create_session_factory(engine)
    search = SearchService(factory, FakeEmbedder())
    return factory, search, tmp_path


@pytest.fixture
def add_letter(client):
    """Legt ein ausgewertetes Dokument mit diesem Empfänger an, Rückgabe ist die Upload-ID."""

    def _add(recipient, certain=True):
        with client.app.state.session_factory() as session:
            upload = UploadRepository(session).create(filename="brief.pdf", chosen_type="Rechnung")
            ExtractionRepository(session).set(
                upload.id, ExtractionStatus.DONE, doc_type="Rechnung", result_json='{"fields": []}'
            )
            PersonService(session).assign(upload.id, recipient, certain=certain)
            return upload.id

    return _add
