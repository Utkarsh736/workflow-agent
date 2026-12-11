from __future__ import annotations

import json
from typing import Any

from agent import loop
from tests.fixtures.fake_llm import ScriptedLLM, tool_call, turn


def _tool_messages(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Read tool results from the conversation recorded on the next LLM call."""
    messages = calls[1]["messages"]
    return [message for message in messages if message["role"] == "tool"]


def test_loop_executes_a_tool_then_returns_the_final_answer(monkeypatch) -> None:
    seen: list[tuple[str, int]] = []

    def fake_get_new_papers(topic: str, max_results: int = 5) -> dict:
        seen.append((topic, max_results))
        return {"new_in_this_call": 1, "titles": ["A paper"]}

    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", fake_get_new_papers)
    fake = ScriptedLLM(
        [
            turn(
                tool_calls=[
                    tool_call("call-1", "get_new_papers", {"topic": "agents", "max_results": 1})
                ]
            ),
            turn("Saved one paper."),
        ]
    )
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Find agents papers.")

    assert result == "Saved one paper."
    assert seen == [("agents", 1)]
    assert fake.remaining == 0
    payload = json.loads(_tool_messages(fake.calls)[0]["content"])
    assert payload["new_in_this_call"] == 1


def test_loop_turns_an_unknown_tool_into_a_readable_error(monkeypatch) -> None:
    fake = ScriptedLLM(
        [
            turn(tool_calls=[tool_call("call-1", "does_not_exist", {})]),
            turn("I could not do that."),
        ]
    )
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Do something.")

    assert result == "I could not do that."
    payload = json.loads(_tool_messages(fake.calls)[0]["content"])
    assert "unknown tool" in payload["error"]


def test_loop_turns_a_tool_exception_into_a_readable_error(monkeypatch) -> None:
    def explode(topic: str) -> dict:
        raise RuntimeError("search failed")

    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", explode)
    fake = ScriptedLLM(
        [
            turn(tool_calls=[tool_call("call-1", "get_new_papers", {"topic": "agents"})]),
            turn("The search failed."),
        ]
    )
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Find agents papers.")

    assert result == "The search failed."
    payload = json.loads(_tool_messages(fake.calls)[0]["content"])
    assert "RuntimeError: search failed" in payload["error"]


def test_loop_stops_at_max_turns(monkeypatch) -> None:
    turns = [
        turn(tool_calls=[tool_call(f"call-{i}", "get_new_papers", {"topic": "agents"})])
        for i in range(loop.MAX_TURNS)
    ]
    fake = ScriptedLLM(turns)
    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", lambda topic: {"ok": True})
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Loop forever.")

    assert result == f"Max turns ({loop.MAX_TURNS}) reached. Stopping."
