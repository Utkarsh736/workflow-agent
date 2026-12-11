from __future__ import annotations

import json

from agent import loop
from tests.fixtures.fake_llm import ScriptedLLM, tool_call, turn


def _tool_result(fake: ScriptedLLM) -> dict:
    messages = fake.calls[1]["messages"]
    tool_message = next(message for message in messages if message["role"] == "tool")
    return json.loads(tool_message["content"])


def test_invalid_tool_arguments_become_a_model_readable_error(monkeypatch) -> None:
    called = False

    def should_not_run(topic: str) -> dict:
        nonlocal called
        called = True
        return {"ok": True}

    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", should_not_run)
    bad_call = tool_call("call-1", "get_new_papers", {})
    bad_call["parse_error"] = "invalid JSON at position 9: Expecting value"
    fake = ScriptedLLM([turn(tool_calls=[bad_call]), turn("I need to retry.")])
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Find papers.")

    assert result == "I need to retry."
    assert called is False
    payload = _tool_result(fake)
    assert "Invalid arguments" in payload["error"]
    assert "JSON object" in payload["error"]


def test_non_dict_tool_arguments_are_rejected(monkeypatch) -> None:
    called = False

    def should_not_run(*_args, **_kwargs) -> dict:
        nonlocal called
        called = True
        return {"ok": True}

    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", should_not_run)
    bad_call = {"id": "call-1", "name": "get_new_papers", "arguments": "not-a-dict"}
    fake = ScriptedLLM([turn(tool_calls=[bad_call]), turn("Retrying.")])
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    result = loop.run_agent("Find papers.")

    assert result == "Retrying."
    assert called is False
    assert "expected a JSON object" in _tool_result(fake)["error"]


def test_tool_error_results_are_json_serializable(monkeypatch) -> None:
    def broken(topic: str) -> dict:
        raise ValueError(f"bad topic: {topic}")

    monkeypatch.setitem(loop.TOOL_REGISTRY, "get_new_papers", broken)
    fake = ScriptedLLM(
        [
            turn(tool_calls=[tool_call("call-1", "get_new_papers", {"topic": "x"})]),
            turn("Done."),
        ]
    )
    monkeypatch.setattr(loop, "chat_with_tools", fake)

    loop.run_agent("Find papers.")

    payload = _tool_result(fake)
    assert payload == {"error": "ValueError: bad topic: x"}
