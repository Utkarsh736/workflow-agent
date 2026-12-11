"""Small scripted LLM doubles used by the tests.

The tests must never call Groq. A scripted model returns pre-built
``AssistantTurn`` objects in order and records the arguments it received.
"""

from __future__ import annotations

import json
from typing import Any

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
