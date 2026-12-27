"""Chat über die eigenen Dokumente: Suche holt passende Abschnitte, ein lokales Sprachmodell antwortet daraus.

Ablauf (RAG): Frage → ``SearchService.search`` (gemischte Suche mit Reranker, Top 5) → nummerierte Abschnitte
im Prompt → Antwort mit Quellen wie ``[2]``. Das Modell läuft in LM Studio (OpenAI-kompatible Schnittstelle).
``ChatModel`` ist die Schnittstelle. Tests setzen ein unechtes Modell ein.

Einschränkungen: kein Verlauf (jede Frage für sich), keine Garantie gegen erfundene Antworten.
Ob eine Antwort fehlt, entscheidet das Modell selbst nach der Anweisung im Prompt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.errors import AppError
from app.services.search import SearchHit, SearchService

TOP_K = 5  # Vorgabe; in der App aus der Einstellung ``CHAT_TOP_K``
NO_ANSWER = "Dazu habe ich in deinen Dokumenten nichts gefunden."

SYSTEM_PROMPT = (
    "Du bist ein Assistent für die eigenen Dokumente des Nutzers. Beantworte die Frage auf Deutsch in ein bis "
    "drei ganzen Sätzen, nur mit Informationen aus den nummerierten Abschnitten. Setze hinter jede Aussage die "
    "Nummer des Abschnitts in eckigen Klammern, z. B. [2]. Steht die Antwort in keinem Abschnitt, antworte genau: "
    f"„{NO_ANSWER}“ Erfinde nichts."
)


class ChatUnavailableError(AppError):
    """Das Sprachmodell (LM Studio) ist nicht erreichbar oder antwortet nicht wie erwartet."""

    status_code = 503
    code = "chat_unavailable"


class ChatModel(Protocol):
    model_name: str

    def complete(self, system: str, user: str) -> str:
        """Antworttext des Modells."""


class LmStudioChatModel:
    def __init__(self, base_url: str, model_name: str, timeout: float = 120) -> None:
        self.model_name = model_name
        self._url = f"{base_url.rstrip('/')}/v1/chat/completions"
        self._timeout = timeout

    def complete(self, system: str, user: str) -> str:
        body = {
            "model": self.model_name,
            "temperature": 0.2,
            "max_tokens": 600,
            "reasoning_effort": "none",  # Qwen3.5 soll nicht erst „nachdenken“ (gemessen: 1 bis 2 s je Antwort)
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        try:
            response = httpx.post(self._url, json=body, timeout=self._timeout)
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"] or ""
        except httpx.HTTPError as error:
            raise ChatUnavailableError(
                f"Das Sprachmodell antwortet nicht. Läuft LM Studio mit {self.model_name}? ({type(error).__name__})"
            ) from error
        except (KeyError, IndexError, ValueError) as error:
            raise ChatUnavailableError("Das Sprachmodell hat eine unerwartete Antwort geschickt.") from error
        # Falls ein Modell doch einen Denkteil mitschickt
        return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


@dataclass
class ChatAnswer:
    answer: str
    hits: list[SearchHit]
    cited: list[int]  # Nummern (1-basiert) der Abschnitte, die die Antwort nennt


def section_text(hit: SearchHit) -> str:
    """Abschnitt mit seinen Überschriften: Oft steht nur dort, worum es geht (z. B. der Kursname über einer Notentabelle)."""
    if not hit.headings:
        return hit.text
    return f"(Überschrift: {' › '.join(hit.headings)})\n{hit.text}"


def build_user_prompt(question: str, hits: list[SearchHit]) -> str:
    sections = "\n\n".join(f"[{n}] {section_text(hit)}" for n, hit in enumerate(hits, start=1))
    return f"Abschnitte:\n{sections}\n\nFrage: {question}"


def cited_numbers(answer: str, count: int) -> list[int]:
    found = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    return sorted(n for n in found if 1 <= n <= count)


class ChatService:
    def __init__(self, search: SearchService, model: ChatModel, top_k: int = TOP_K) -> None:
        self._search = search
        self._model = model
        self._top_k = top_k

    @property
    def model_name(self) -> str:
        return self._model.model_name

    def set_model(self, name: str) -> None:
        """Wechselt das Modell für alle folgenden Fragen (gilt bis zum Neustart)."""
        self._model.model_name = name

    def ask(self, question: str) -> ChatAnswer:
        question = question.strip()
        hits = self._search.search(question, limit=self._top_k)
        if not hits:
            # Ohne Abschnitte gibt es nichts, woraus das Modell antworten dürfte
            return ChatAnswer(answer=NO_ANSWER, hits=[], cited=[])
        answer = self._model.complete(SYSTEM_PROMPT, build_user_prompt(question, hits))
        if not answer:
            raise ChatUnavailableError("Das Sprachmodell hat eine leere Antwort geschickt.")
        return ChatAnswer(answer=answer, hits=hits, cited=cited_numbers(answer, len(hits)))
