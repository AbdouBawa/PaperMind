"""POST /api/chat und ChatService: Antwort mit Quellen, leerer Index, Fehler des Sprachmodells."""

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.features.chat.service import NO_ANSWER, ChatService, ChatUnavailableError, LmStudioChatModel, cited_numbers
from app.main import create_app
from tests.conftest import existing_types_payload
from tests.doc_helpers import make_letter
from tests.test_search_service import FakeEmbedder


class FakeChatModel:
    """Antwortet fest und merkt sich den Prompt."""

    model_name = "unecht"

    def __init__(self, answer="Der Widerspruch ist innerhalb eines Monats einzulegen [1].", error=None):
        self.answer = answer
        self.error = error
        self.prompts: list[str] = []

    def complete(self, system: str, user: str) -> str:
        self.prompts.append(user)
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def chat_model():
    return FakeChatModel()


@pytest.fixture
def chat_client(settings, paperless_mock, chat_model):
    paperless_mock.get("/api/document_types/").respond(200, json=existing_types_payload())
    app = create_app(settings, embedder=FakeEmbedder(), chat_model=chat_model)
    with TestClient(app) as test_client:
        yield test_client


def _index(client):
    service = client.app.state.search_service
    service.index_document(1, make_letter(heading="Bewilligung", paragraph="Die Heizkosten werden monatlich gezahlt."))
    service.index_document(
        2, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen.")
    )


def test_antwort_mit_quellen(chat_client, chat_model):
    _index(chat_client)
    response = chat_client.post("/api/chat", json={"question": "Bis wann Widerspruch?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == chat_model.answer
    assert body["model"] == "unecht"
    assert body["sources"][0]["n"] == 1
    assert body["sources"][0]["cited"] is True
    assert all(s["cited"] is False for s in body["sources"][1:])
    # Die Abschnitte stehen nummeriert im Prompt, die Frage am Ende
    assert "[1] " in chat_model.prompts[0]
    # Überschriften gehen mit ans Modell, nicht nur der Text darunter
    assert "(Überschrift: Rechtsbehelf)" in chat_model.prompts[0]
    assert chat_model.prompts[0].endswith("Frage: Bis wann Widerspruch?")


def test_ohne_dokumente_kein_aufruf_des_modells(chat_client, chat_model):
    body = chat_client.post("/api/chat", json={"question": "Heizkosten?"}).json()
    assert body["answer"] == NO_ANSWER
    assert body["sources"] == []
    assert chat_model.prompts == []


def test_leere_und_zu_lange_frage_gibt_422(chat_client):
    for question in ("", "   ", "x" * 501):
        response = chat_client.post("/api/chat", json={"question": question})
        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


def test_modell_nicht_erreichbar_gibt_503(chat_client, chat_model):
    _index(chat_client)
    chat_model.error = ChatUnavailableError("Das Sprachmodell antwortet nicht.")
    response = chat_client.post("/api/chat", json={"question": "Heizkosten?"})
    assert response.status_code == 503
    assert response.json()["code"] == "chat_unavailable"


def test_quellennummern_nur_im_bereich():
    assert cited_numbers("A [1], B [3] und [9].", 5) == [1, 3]
    assert cited_numbers("Bis zum 20. [1, 2]. Siehe [4,9].", 5) == [1, 2, 4]
    assert cited_numbers(NO_ANSWER, 5) == []


@respx.mock
def test_lmstudio_modell_verbindungsfehler_und_denkteil():
    model = LmStudioChatModel("http://lm.test", "qwen")
    route = respx.post("http://lm.test/v1/chat/completions")
    route.respond(200, json={"choices": [{"message": {"content": "<think>hm</think> Drei Monate [1]."}}]})
    assert model.complete("s", "u") == "Drei Monate [1]."
    route.mock(side_effect=httpx.ConnectError("aus"))
    with pytest.raises(ChatUnavailableError):
        model.complete("s", "u")
    route.mock(return_value=httpx.Response(200, json={"unerwartet": True}))
    with pytest.raises(ChatUnavailableError):
        model.complete("s", "u")


def test_chat_nimmt_so_viele_abschnitte_wie_eingestellt():
    class CountingSearch:
        limits: list[int] = []

        def search(self, question, limit=5, upload_id=None):
            self.limits.append(limit)
            return []

    search = CountingSearch()
    ChatService(search, FakeChatModel(), top_k=10).ask("Frage")
    assert search.limits == [10]
