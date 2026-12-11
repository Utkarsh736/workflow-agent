from __future__ import annotations

import pytest

from agent import llm
from agent.llm import LLMError, chat, chat_with_tools
from tests.fixtures.fake_llm import (
    FakeClient,
    api_status_error,
    fake_response,
    usage,
)


@pytest.fixture
def no_sleep(monkeypatch) -> list[int]:
    waits: list[int] = []
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: waits.append(seconds))
    return waits


def test_chat_retries_rate_limits(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([api_status_error(429), fake_response("hello")]),
    )

    result = chat("system", "user", max_retries=1)

    assert result.text == "hello"
    assert no_sleep == [llm.RETRY_BACKOFF_SECONDS[0]]


def test_chat_retries_server_errors(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([api_status_error(503), fake_response("recovered")]),
    )

    result = chat("system", "user", max_retries=1)

    assert result.text == "recovered"
    assert len(no_sleep) == 1


def test_chat_does_not_retry_client_errors(monkeypatch, no_sleep) -> None:
    client = FakeClient([api_status_error(400)])
    monkeypatch.setattr(llm, "_get_client", lambda: client)

    with pytest.raises(Exception) as exc_info:
        chat("system", "user", max_retries=3)

    assert getattr(exc_info.value, "status_code", None) == 400
    assert no_sleep == []
    assert len(client.completions.calls) == 1


def test_chat_raises_after_the_retry_budget(monkeypatch, no_sleep) -> None:
    client = FakeClient([api_status_error(429), api_status_error(429)])
    monkeypatch.setattr(llm, "_get_client", lambda: client)

    with pytest.raises(LLMError, match="failed after 2 attempts"):
        chat("system", "user", max_retries=1)

    assert len(client.completions.calls) == 2
    assert len(no_sleep) == 1


def test_chat_with_tools_retries_server_errors(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([api_status_error(500), fake_response("done")]),
    )

    turn = chat_with_tools(messages=[], tools=[], max_retries=1)

    assert turn.text == "done"
    assert len(no_sleep) == 1


def test_client_disables_sdk_retries_and_sets_a_timeout(monkeypatch) -> None:
    captured: dict = {}

    class FakeGroq:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm, "Groq", FakeGroq)

    llm._get_client()

    assert captured["api_key"] == "test-key"
    assert captured["max_retries"] == 0
    assert captured["timeout"] == llm.DEFAULT_TIMEOUT_SECONDS


def test_missing_api_key_raises_a_clear_error(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(LLMError, match="GROQ_API_KEY is not set"):
        llm._get_client()


def test_chat_uses_token_usage(monkeypatch, no_sleep) -> None:
    response = fake_response("answer", token_usage=usage(prompt=7, completion=3))
    monkeypatch.setattr(llm, "_get_client", lambda: FakeClient([response]))

    result = chat("system", "user")

    assert result.input_tokens == 7
    assert result.output_tokens == 3
    assert result.total_tokens == 10
