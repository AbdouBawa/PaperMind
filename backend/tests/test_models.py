"""Modellwahl und Auswerfen (/api/models): Liste, Laden, Auswerfen, Sperre beim Lesen. LM Studio mit respx."""

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.db.models import ReadState, ReadStatus
from app.features.chat.service import LmStudioChatModel
from app.features.extraction.model import LmStudioJsonModel
from app.features.llm.model_choice import LmStudioModels, ModelInfo, ModelManagerError
from app.features.llm.readiness import ModelReadiness
from app.main import create_app
from tests.conftest import existing_types_payload
from tests.test_chat import FakeChatModel
from tests.test_extraction import FakeJsonModel
from tests.test_search_service import FakeEmbedder


class FakeManager:
    def __init__(self):
        self.models = [ModelInfo("modell-a", True), ModelInfo("modell-b", False)]
        self.calls: list[str] = []
        self.down = False

    def list_models(self):
        if self.down:
            raise ModelManagerError("Die Modellliste ist nicht abrufbar. Läuft LM Studio?")
        return self.models

    def start(self):
        self.calls.append("start")
        self.down = False

    def activate(self, name):
        self.calls.append(f"activate {name}")
        self.models = [ModelInfo(m.name, m.name == name) for m in self.models]

    def eject(self):
        self.calls.append("eject")
        self.models = [ModelInfo(m.name, False) for m in self.models]


@pytest.fixture
def manager():
    return FakeManager()


@pytest.fixture
def models_client(settings, paperless_mock, manager):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    app = create_app(
        settings,
        embedder=FakeEmbedder(),
        chat_model=FakeChatModel(),
        extraction_model=FakeJsonModel(),
        model_manager=manager,
    )
    with TestClient(app) as test_client:
        yield test_client


def test_list_models(models_client):
    body = models_client.get("/api/models").json()
    assert body["current"] == "unecht"
    assert body["available"] == [{"name": "modell-a", "loaded": True}, {"name": "modell-b", "loaded": False}]


def test_switch_to_loaded_model_does_not_load(models_client, manager):
    response = models_client.put("/api/models", json={"model": "modell-a"})
    assert response.status_code == 200
    assert response.json()["current"] == "modell-a"
    assert manager.calls == []


def test_switch_to_unloaded_model_loads_it(models_client, manager):
    response = models_client.put("/api/models", json={"model": "modell-b"})
    assert response.status_code == 200
    assert manager.calls == ["activate modell-b"]
    assert models_client.app.state.chat_service.model_name == "modell-b"
    assert models_client.app.state.extraction_service.model_name == "modell-b"
    assert [m["loaded"] for m in response.json()["available"]] == [False, True]


def test_choice_survives_a_restart(settings, paperless_mock, manager, tmp_path):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    settings.database_url = f"sqlite:///{tmp_path / 'modell.db'}"
    with TestClient(create_app(settings, embedder=FakeEmbedder(), model_manager=manager)) as client:
        assert client.get("/api/models").json()["current"] == settings.chat_model
        client.put("/api/models", json={"model": "modell-b"})
    with TestClient(create_app(settings, embedder=FakeEmbedder(), model_manager=manager)) as client:
        assert client.get("/api/models").json()["current"] == "modell-b"
        assert client.app.state.extraction_service.model_name == "modell-b"


def test_unknown_model_is_rejected(models_client, manager):
    response = models_client.put("/api/models", json={"model": "gibt-es-nicht"})
    assert response.status_code == 422
    assert manager.calls == []
    assert models_client.get("/api/models").json()["current"] == "unecht"


def test_eject(models_client, manager):
    response = models_client.post("/api/models/eject")
    assert response.status_code == 200
    assert manager.calls == ["eject"]
    assert all(not m["loaded"] for m in response.json()["available"])


def test_eject_and_load_blocked_while_reading(models_client, manager):
    with models_client.app.state.session_factory() as session:
        session.add(ReadState(upload_id=1, status=ReadStatus.READING.value))
        session.commit()
    assert models_client.post("/api/models/eject").status_code == 409
    assert models_client.put("/api/models", json={"model": "modell-b"}).status_code == 409
    assert manager.calls == []
    # Ein schon geladenes Modell darf man trotzdem wählen
    assert models_client.put("/api/models", json={"model": "modell-a"}).status_code == 200


def test_lm_studio_down_gives_503(models_client, manager):
    manager.down = True
    for response in (models_client.get("/api/models"), models_client.post("/api/models/eject")):
        assert response.status_code == 503
        assert "LM Studio" in response.json()["detail"]


def test_start_brings_the_list_back(models_client, manager):
    manager.down = True
    response = models_client.post("/api/models/start")
    assert response.status_code == 200
    assert [m["name"] for m in response.json()["available"]] == ["modell-a", "modell-b"]
    assert manager.calls == ["start"]


BASE = "http://lm:1234/api/v1/models"
ENTRIES = {
    "models": [
        {"key": "chat", "type": "llm", "loaded_instances": [{"id": "chat"}]},
        {"key": "anderes", "type": "llm", "loaded_instances": []},
        {"key": "leser", "type": "llm", "loaded_instances": [{"id": "leser"}]},
        {"key": "lightonocr-3-4b", "type": "llm", "loaded_instances": []},
        {"key": "embed", "type": "embedding", "loaded_instances": [{"id": "embed"}]},
    ]
}


@respx.mock
def test_lm_studio_list_filters():
    respx.get(BASE).respond(200, json=ENTRIES)
    result = LmStudioModels("http://lm:1234", "leser", 16384).list_models()
    assert result == [ModelInfo("chat", True), ModelInfo("anderes", False)]


@respx.mock
def test_lm_studio_activate_unloads_old_and_loads_with_context():
    respx.get(BASE).respond(200, json=ENTRIES)
    unload = respx.post(f"{BASE}/unload").respond(200, json={})
    load = respx.post(f"{BASE}/load").respond(200, json={})
    LmStudioModels("http://lm:1234", "leser", 16384).activate("anderes")
    assert [r.request.content for r in unload.calls] == [b'{"instance_id":"chat"}']
    assert load.calls[0].request.content == b'{"model":"anderes","context_length":16384}'


@respx.mock
def test_lm_studio_eject_includes_reader():
    respx.get(BASE).respond(200, json=ENTRIES)
    unload = respx.post(f"{BASE}/unload").respond(200, json={})
    LmStudioModels("http://lm:1234", "leser", 16384).eject()
    ids = sorted(r.request.content for r in unload.calls)
    assert ids == [b'{"instance_id":"chat"}', b'{"instance_id":"leser"}']


@respx.mock
def test_lm_studio_errors_are_german():
    respx.get(BASE).mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(ModelManagerError, match="LM Studio"):
        LmStudioModels("http://lm:1234", "leser", 16384).list_models()


@respx.mock
def test_lm_studio_start_runs_the_command_and_checks_the_answer():
    started = []
    models = LmStudioModels("http://lm:1234", "leser", 16384, start_server=lambda: started.append(True))
    respx.get(BASE).respond(200, json=ENTRIES)
    models.start()
    assert started == [True]
    respx.get(BASE).mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(ModelManagerError, match="ließ sich nicht starten"):
        models.start()


def test_parallel_switch_is_refused(models_client, manager):
    from app.features.llm import routes as models_api

    assert models_api.switch_lock.acquire(blocking=False)
    try:
        assert models_client.put("/api/models", json={"model": "modell-b"}).status_code == 409
        assert models_client.post("/api/models/eject").status_code == 409
    finally:
        models_api.switch_lock.release()
    assert manager.calls == []


@respx.mock
def test_lm_studio_unexpected_list_is_503():
    respx.get(BASE).respond(200, json={"models": [{"type": "llm"}]})
    with pytest.raises(ModelManagerError):
        LmStudioModels("http://lm:1234", "leser", 16384).list_models()


# --- Auswerfen nach Leerlauf -------------------------------------------------------------------------------------


def test_idle_watcher_ejects_after_idle_and_not_before(models_client, manager):
    from app.features.llm.model_idle import ModelIdleWatcher

    watcher = ModelIdleWatcher(models_client.app.state.session_factory, manager, minutes=1)
    assert watcher.check() is False and manager.calls == []  # gerade erst benutzt
    watcher._last_activity -= 61
    assert watcher.check() is True and manager.calls == ["eject"]
    assert watcher.check() is False and manager.calls == ["eject"]  # nicht noch einmal
    watcher.touch()
    watcher._last_activity -= 61
    assert watcher.check() is True


def test_idle_watcher_waits_while_reading(models_client, manager):
    from app.features.llm.model_idle import ModelIdleWatcher

    with models_client.app.state.session_factory() as session:
        session.add(ReadState(upload_id=1, status=ReadStatus.READING.value))
        session.commit()
    watcher = ModelIdleWatcher(models_client.app.state.session_factory, manager, minutes=1)
    watcher._last_activity -= 600
    assert watcher.check() is False
    assert manager.calls == []


def test_idle_watcher_skips_when_switching(models_client, manager):
    from app.features.llm.model_idle import ModelIdleWatcher, switch_lock

    watcher = ModelIdleWatcher(models_client.app.state.session_factory, manager, minutes=1)
    watcher._last_activity -= 600
    assert switch_lock.acquire(blocking=False)
    try:
        assert watcher.check() is False
    finally:
        switch_lock.release()
    assert manager.calls == []


def loaded(context, maximum=262144):
    instance = {"id": "chat", "config": {"context_length": context}}
    return {
        "models": [{"key": "chat", "type": "llm", "max_context_length": maximum, "loaded_instances": [instance]}],
    }


@respx.mock
@pytest.mark.parametrize(
    ("entries", "reloads"),
    [(loaded(8192), 1), (loaded(16384), 0), (loaded(8192, maximum=8192), 0), (ENTRIES, 0)],
    ids=["zu klein", "passt", "mehr kann das Modell nicht", "ohne Angabe"],
)
def test_model_loaded_by_lm_studio_itself_gets_the_full_context(entries, reloads):
    """LM Studio lädt bei einer Anfrage auch von selbst, dann passen lange Dokumente nicht hinein."""
    respx.get(BASE).respond(200, json=entries)
    unload = respx.post(f"{BASE}/unload").respond(200, json={})
    load = respx.post(f"{BASE}/load").respond(200, json={})
    ModelReadiness(LmStudioModels("http://lm:1234", "leser", 16384))("chat")
    assert (unload.call_count, load.call_count) == (reloads, reloads)


@respx.mock
def test_model_is_prepared_before_the_request_and_a_failure_there_does_not_stop_it():
    respx.get(BASE).mock(side_effect=httpx.ConnectError("aus"))
    respx.post("http://lm:1234/v1/chat/completions").respond(
        200, json={"choices": [{"message": {"content": '{"a": 1}'}}]}
    )
    prepare = ModelReadiness(LmStudioModels("http://lm:1234", "leser", 16384))
    assert LmStudioJsonModel("http://lm:1234", "chat", prepare=prepare).complete_json("", "", {}, 10) == {"a": 1}
    assert LmStudioChatModel("http://lm:1234", "chat", prepare=prepare).complete("", "") == '{"a": 1}'
