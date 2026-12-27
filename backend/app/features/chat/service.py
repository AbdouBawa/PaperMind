"""Chat über die eigenen Dokumente: Suche holt passende Abschnitte, ein lokales Sprachmodell antwortet daraus.

Ablauf (RAG): Frage → ``SearchService.search`` (gemischte Suche mit Reranker, Top 5) → nummerierte Abschnitte
im Prompt → Antwort mit Quellen wie ``[2]``. Das Modell läuft in LM Studio (OpenAI-kompatible Schnittstelle).
``ChatModel`` ist die Schnittstelle. Tests setzen ein unechtes Modell ein.

Das ist der einfache Weg (``POST /chat``). Die Oberfläche nutzt das Gespräch mit Werkzeugen (``conversation.py``).

Einschränkungen: kein Verlauf (jede Frage für sich), keine Garantie gegen erfundene Antworten.
Ob eine Antwort fehlt, entscheidet das Modell selbst nach der Anweisung im Prompt.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from app.errors import AppError
from app.features.search.service import SearchHit, SearchService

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


@dataclass
class ToolCall:
    """Das Modell will ein Werkzeug benutzen. ``arguments`` ist JSON-Text und kann ungültig sein."""

    id: str = ""
    name: str = ""
    arguments: str = ""


@dataclass
class ModelTurn:
    """Was das Modell in einer Runde insgesamt geschickt hat."""

    text: str = ""
    calls: list[ToolCall] = field(default_factory=list)


class ChatModel(Protocol):
    model_name: str

    def complete(self, system: str, user: str) -> str:
        """Antworttext des Modells."""

    def stream(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]], turn: ModelTurn, *, must_call: bool = False
    ) -> Iterator[str]:
        """Liefert den Text stückweise und sammelt Text und Werkzeugaufrufe in ``turn``.

        ``must_call``: Das Modell muss ein Werkzeug benutzen und darf nicht aus dem Gedächtnis antworten.
        """


class LmStudioChatModel:
    def __init__(
        self,
        base_url: str,
        model_name: str,
        timeout: float = 120,
        prepare: Callable[[str], None] | None = None,
    ) -> None:
        self.model_name = model_name
        self._url = f"{base_url.rstrip('/')}/v1/chat/completions"
        self._timeout = timeout
        self._prepare = prepare

    def _make_ready(self) -> None:
        if self._prepare is not None:
            self._prepare(self.model_name)

    def complete(self, system: str, user: str) -> str:
        body = {
            "model": self.model_name,
            "temperature": 0.2,
            "max_tokens": 600,
            "reasoning_effort": "none",  # Qwen3.5 soll nicht erst „nachdenken“ (gemessen: 1 bis 2 s je Antwort)
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        self._make_ready()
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

    def stream(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]], turn: ModelTurn, *, must_call: bool = False
    ) -> Iterator[str]:
        body: dict[str, Any] = {
            "model": self.model_name,
            "temperature": 0.2,
            "max_tokens": 800,
            "reasoning_effort": "none",
            "stream": True,
            "messages": messages,
        }
        # Kein ``tool_choice: none``: Gemma schreibt den Werkzeugaufruf dann als Text in die Antwort (ausprobiert)
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "required" if must_call else "auto"
        self._make_ready()
        try:
            with httpx.stream("POST", self._url, json=body, timeout=self._timeout) as response:
                response.raise_for_status()
                finished = False
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        finished = True
                        break
                    text = _read_chunk(json.loads(data), turn)
                    if text:
                        yield text
        except httpx.HTTPError as error:
            raise ChatUnavailableError(
                f"Das Sprachmodell antwortet nicht. Läuft LM Studio mit {self.model_name}? ({type(error).__name__}) "
                "Die Suche und die Aufgaben gehen auch ohne."
            ) from error
        except (KeyError, IndexError, TypeError, AttributeError, ValueError) as error:
            raise ChatUnavailableError("Das Sprachmodell hat eine unerwartete Antwort geschickt.") from error
        if not finished:
            raise ChatUnavailableError(
                "Das Sprachmodell hat mitten in der Antwort aufgehört. Bitte noch einmal fragen."
            )


def _read_chunk(chunk: dict[str, Any], turn: ModelTurn) -> str:
    """Ein Stück aus dem Datenstrom. Fehler schickt LM Studio mit Status 200 als eigenes Ereignis."""
    if "error" in chunk:
        error = chunk["error"]
        reason = error.get("message") if isinstance(error, dict) else error
        raise ChatUnavailableError(f"Das Sprachmodell meldet einen Fehler: {reason}")
    if not chunk["choices"]:
        return ""
    delta = chunk["choices"][0].get("delta") or {}
    for part in delta.get("tool_calls") or []:
        while len(turn.calls) <= part["index"]:
            turn.calls.append(ToolCall())
        call, function = turn.calls[part["index"]], part.get("function") or {}
        call.id = part.get("id") or call.id
        call.name += function.get("name") or ""
        call.arguments += function.get("arguments") or ""
    text = str(delta.get("content") or "")
    turn.text += text
    return text


@dataclass
class ChatAnswer:
    answer: str
    hits: list[SearchHit]
    cited: list[int]  # Nummern (1-basiert) der Abschnitte, die die Antwort nennt


def section_text(hit: SearchHit) -> str:
    """Abschnitt mit seinen Überschriften: Oft steht nur dort, worum es geht (z. B. ein Kursname)."""
    if not hit.headings:
        return hit.text
    return f"(Überschrift: {' › '.join(hit.headings)})\n{hit.text}"


def build_user_prompt(question: str, hits: list[SearchHit]) -> str:
    sections = "\n\n".join(f"[{n}] {section_text(hit)}" for n, hit in enumerate(hits, start=1))
    return f"Abschnitte:\n{sections}\n\nFrage: {question}"


def cited_numbers(answer: str, count: int) -> list[int]:
    """Auch „[1, 2]“: So fasst das Modell mehrere Quellen manchmal zusammen."""
    found = {int(n) for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer) for n in group.split(",")}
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
