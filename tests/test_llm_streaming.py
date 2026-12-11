from __future__ import annotations

import pytest

from agent import llm, tools
from agent.llm import LLMError, LLMStreamError, chat_stream
from tests.fixtures.fake_llm import (
    FakeClient,
    connection_error,
    fake_chunk,
    usage,
)


@pytest.fixture
def no_sleep(monkeypatch) -> list[int]:
    waits: list[int] = []
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: waits.append(seconds))
    return waits


def _good_stream() -> list:
    return [
        fake_chunk("Hello"),
        fake_chunk(" world", finish_reason="stop", token_usage=usage(4, 2)),
    ]


def _partial_then_fail():
    yield fake_chunk("partial output")
    raise connection_error()


def test_stream_returns_text_and_usage(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(llm, "_get_client", lambda: FakeClient([_good_stream()]))

    result = chat_stream("system", "user")

    assert result.text == "Hello world"
    assert result.input_tokens == 4
    assert result.output_tokens == 2
    assert no_sleep == []


def test_stream_retries_before_the_first_token(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([connection_error(), _good_stream()]),
    )

    result = chat_stream("system", "user", max_retries=1)

    assert result.text == "Hello world"
    assert len(no_sleep) == 1


def test_stream_never_returns_partial_text_as_success(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([_partial_then_fail(), _good_stream()]),
    )

    with pytest.raises(LLMStreamError) as exc_info:
        chat_stream("system", "user", max_retries=3)

    assert exc_info.value.partial_text == "partial output"
    assert "partial" in str(exc_info.value)
    assert no_sleep == []


def test_empty_stream_is_an_error(monkeypatch, no_sleep) -> None:
    monkeypatch.setattr(
        llm,
        "_get_client",
        lambda: FakeClient([[fake_chunk(finish_reason="stop")]]),
    )

    with pytest.raises(LLMError, match="empty streamed response"):
        chat_stream("system", "user", max_retries=0)


def test_summarize_paper_propagates_a_stream_failure(monkeypatch) -> None:
    def fail_stream(**_kwargs):
        raise LLMStreamError("stream broke", partial_text="half a summary")

    monkeypatch.setattr(tools, "chat_stream", fail_stream)

    with pytest.raises(LLMStreamError, match="stream broke"):
        tools.summarize_paper("title", "abstract")
