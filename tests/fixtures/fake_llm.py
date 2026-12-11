"""Small scripted LLM doubles used by the tests.

The tests must never call Groq. A scripted model returns pre-built
``AssistantTurn`` objects in order and records the arguments it received.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import groq
import httpx

from agent.llm import AssistantTurn


def tool_call(call_id: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Build one tool call as the agent loop sees it."""
    return {"id": call_id, "name": name, "arguments": arguments}


def turn(text: str = "", tool_calls: list[dict[str, Any]] | None = None) -> AssistantTurn:
    """Build one assistant turn, including the message sent back to the API."""
    calls = tool_calls or []
    message: dict[str, Any] = {"role": "assistant", "content": text or None}
    if calls:
        message["tool_calls"] = [
            {
                "id": call["id"],
                "type": "function",
                "function": {
                    "name": call["name"],
                    "arguments": json.dumps(call["arguments"]),
                },
            }
            for call in calls
        ]
    return AssistantTurn(message=message, text=text, tool_calls=list(calls))


class ScriptedLLM:
    """Callable that returns scripted turns, one per invocation."""

    def __init__(self, turns: list[AssistantTurn]) -> None:
        self._turns = list(turns)
        self.calls: list[dict[str, Any]] = []

    def __call__(self, **kwargs: Any) -> AssistantTurn:
        self.calls.append(kwargs)
        if not self._turns:
            raise AssertionError("ScriptedLLM ran out of turns")
        return self._turns.pop(0)

    @property
    def remaining(self) -> int:
        return len(self._turns)


def usage(prompt: int = 10, completion: int = 5) -> SimpleNamespace:
    return SimpleNamespace(
        prompt_tokens=prompt,
        completion_tokens=completion,
        total_tokens=prompt + completion,
    )


def fake_tool_call(call_id: str, name: str, arguments: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def fake_response(
    text: str = "",
    tool_calls: list[SimpleNamespace] | None = None,
    token_usage: SimpleNamespace | None = None,
) -> SimpleNamespace:
    message = SimpleNamespace(content=text, tool_calls=tool_calls or [])
    choice = SimpleNamespace(message=message, finish_reason="stop")
    return SimpleNamespace(choices=[choice], usage=token_usage or usage())


def fake_chunk(
    content: str | None = None,
    finish_reason: str | None = None,
    token_usage: SimpleNamespace | None = None,
) -> SimpleNamespace:
    delta = SimpleNamespace(content=content)
    choice = SimpleNamespace(delta=delta, finish_reason=finish_reason)
    return SimpleNamespace(
        choices=[choice],
        x_groq=SimpleNamespace(usage=token_usage or usage()) if finish_reason is not None else None,
    )


class FakeCompletions:
    def __init__(self, items: list[Any]) -> None:
        self._items = list(items)
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if not self._items:
            raise AssertionError("FakeCompletions ran out of responses")
        item = self._items.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


class FakeClient:
    """Minimal Groq client surface: ``client.chat.completions.create``."""

    def __init__(self, items: list[Any]) -> None:
        self.completions = FakeCompletions(items)
        self.chat = SimpleNamespace(completions=self.completions)


def api_status_error(status: int) -> groq.APIStatusError:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(status, request=request)
    return groq.APIStatusError(f"HTTP {status}", response=response, body=None)


def connection_error() -> groq.APIConnectionError:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return groq.APIConnectionError(request=request)


def failing_stream(*_args: Any, **_kwargs: Any):
    raise connection_error()
    yield  # pragma: no cover
