from __future__ import annotations

from typing import Any

import arxiv
import pytest
import requests

from agent import tools


class FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200) -> None:
        self.content = content
        self.status_code = status_code


class FakeSession:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"url": url, **kwargs})
        return self.response


@pytest.fixture(autouse=True)
def fast_limiter(monkeypatch) -> None:
    monkeypatch.setattr(tools._limiter, "wait", lambda: None)


def _client_with(session: FakeSession) -> arxiv.Client:
    client = arxiv.Client(page_size=100, delay_seconds=0.0, num_retries=0)
    client._session = session  # type: ignore[assignment]
    return client


def test_search_arxiv_parses_the_atom_fixture(monkeypatch, arxiv_feed_xml) -> None:
    session = FakeSession(FakeResponse(arxiv_feed_xml))
    monkeypatch.setattr(tools, "_make_arxiv_client", lambda: _client_with(session))

    papers = tools.search_arxiv("agents", max_results=2)

    assert len(papers) == 2
    assert papers[0]["id"] == "2601.00001v1"
    assert papers[0]["title"] == "A Fixture Paper about Agents"
    assert papers[0]["url"] == "http://arxiv.org/abs/2601.00001v1"
    assert papers[0]["authors"] == ["Ada Lovelace", "Alan Turing"]
    assert papers[1]["id"] == "2601.00002v3"
    assert session.calls[0]["headers"] == {"user-agent": arxiv._USER_AGENT}


def test_make_arxiv_client_disables_duplicate_retries() -> None:
    client = tools._make_arxiv_client()

    assert client.num_retries == 0
    assert client.delay_seconds == 0.0
    assert isinstance(client._session, tools._TimeoutSession)


def test_arxiv_session_applies_an_explicit_timeout(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    def fake_send(self, request, **kwargs):
        captured.update(kwargs)
        return requests.Response()

    monkeypatch.setattr(requests.Session, "send", fake_send)

    session = tools._TimeoutSession()
    prepared = requests.Request("GET", "https://export.arxiv.org/api/query").prepare()
    session.send(prepared)

    assert captured["timeout"] == tools.ARXIV_TIMEOUT_SECONDS


def test_retry_with_backoff_retries_429(monkeypatch) -> None:
    attempts = 0
    sleeps: list[int] = []

    def flaky():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise arxiv.HTTPError("https://export.arxiv.org/api/query", 0, 429)
        return ["paper"]

    monkeypatch.setattr(tools.time, "sleep", lambda seconds: sleeps.append(seconds))

    result = tools._retry_with_backoff(flaky, max_retries=1)

    assert result == ["paper"]
    assert attempts == 2
    assert sleeps == [30]


def test_retry_with_backoff_does_not_retry_other_errors(monkeypatch) -> None:
    attempts = 0
    sleeps: list[int] = []

    def broken():
        nonlocal attempts
        attempts += 1
        raise arxiv.HTTPError("https://export.arxiv.org/api/query", 0, 503)

    monkeypatch.setattr(tools.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(arxiv.HTTPError):
        tools._retry_with_backoff(broken, max_retries=3)

    assert attempts == 1
    assert sleeps == []
