from __future__ import annotations

from agent import llm
from agent.llm import _parse_tool_arguments, chat_with_tools
from tests.fixtures.fake_llm import FakeClient, fake_response, fake_tool_call


def test_parse_tool_arguments_accepts_an_object() -> None:
    arguments, error = _parse_tool_arguments('{"topic": "agents", "max_results": 2}')

    assert arguments == {"topic": "agents", "max_results": 2}
    assert error is None


def test_parse_tool_arguments_treats_empty_as_no_arguments() -> None:
    assert _parse_tool_arguments(None) == ({}, None)
    assert _parse_tool_arguments("") == ({}, None)
    assert _parse_tool_arguments("{}") == ({}, None)


def test_parse_tool_arguments_reports_invalid_json() -> None:
    arguments, error = _parse_tool_arguments('{"topic": ')

    assert arguments == {}
    assert error is not None
    assert "invalid JSON" in error


def test_parse_tool_arguments_rejects_non_objects() -> None:
    for raw in ("[]", "42", '"agents"', "null"):
        arguments, error = _parse_tool_arguments(raw)
        assert arguments == {}
        assert error is not None
        assert "must be a JSON object" in error


def test_chat_with_tools_keeps_invalid_json_as_a_parsed_error(monkeypatch) -> None:
    response = fake_response(
        tool_calls=[fake_tool_call("call-1", "get_new_papers", '{"topic": ')],
    )
    monkeypatch.setattr(llm, "_get_client", lambda: FakeClient([response]))

    turn = chat_with_tools(messages=[], tools=[])

    assert len(turn.tool_calls) == 1
    call = turn.tool_calls[0]
    assert call["id"] == "call-1"
    assert call["name"] == "get_new_papers"
    assert call["arguments"] == {}
    assert "invalid JSON" in call["parse_error"]
    # The raw invalid arguments are preserved for the assistant message.
    assert turn.message["tool_calls"][0]["function"]["arguments"] == '{"topic": '


def test_chat_with_tools_parses_valid_arguments(monkeypatch) -> None:
    response = fake_response(
        tool_calls=[
            fake_tool_call("call-1", "get_new_papers", '{"topic": "agents", "max_results": 1}')
        ],
    )
    monkeypatch.setattr(llm, "_get_client", lambda: FakeClient([response]))

    turn = chat_with_tools(messages=[], tools=[])

    assert turn.tool_calls[0]["arguments"] == {"topic": "agents", "max_results": 1}
    assert "parse_error" not in turn.tool_calls[0]
