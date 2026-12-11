from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from agent import tools
from agent.memory import check_seen, mark_seen
from agent.sessions import get_papers, paper_count


@pytest.fixture
def config(tmp_path):
    return {
        "db_path": str(tmp_path / "data" / "memory.db"),
        "digest_dir": str(tmp_path / "digest"),
        "llm_model": "fake-model",
        "llm_max_tokens": 100,
        "llm_temperature": 0.0,
    }


@pytest.fixture
def fake_search(monkeypatch, sample_papers):
    calls: list[tuple[str, int]] = []

    def search(topic: str, max_results: int = 5) -> list[dict[str, Any]]:
        calls.append((topic, max_results))
        return [dict(paper) for paper in sample_papers[:max_results]]

    monkeypatch.setattr(tools, "search_arxiv", search)
    return calls


@pytest.fixture
def fake_summary(monkeypatch):
    calls: list[str] = []

    def summarize(title: str, **_kwargs: Any) -> dict[str, Any]:
        calls.append(title)
        return {
            "summary": f"- Summary for {title}.",
            "total_tokens": 12,
        }

    monkeypatch.setattr(tools, "summarize_paper", summarize)
    return calls


def _use_config(monkeypatch, config) -> None:
    monkeypatch.setattr(tools, "load_config", lambda: dict(config))


def test_summary_failure_keeps_successes_and_retries_the_failure(
    monkeypatch, config, fake_search
) -> None:
    _use_config(monkeypatch, config)

    def sometimes_failing_summary(title: str, **_kwargs: Any) -> dict[str, Any]:
        if "Second" in title:
            raise RuntimeError("summarizer went offline")
        return {"summary": f"- Summary for {title}.", "total_tokens": 12}

    monkeypatch.setattr(tools, "summarize_paper", sometimes_failing_summary)

    result = tools.get_new_papers("agents", max_results=2)

    assert result["new_in_this_call"] == 1
    assert result["run_total"] == 1
    assert len(result["errors"]) == 1
    assert result["errors"][0]["stage"] == "summarize"
    assert "summarizer went offline" in result["errors"][0]["error"]

    assert paper_count() == 1
    assert [paper["title"] for paper in get_papers()] == ["A Fixture Paper about Agents"]
    assert check_seen("2601.00001v1", db_path=config["db_path"]) is False
    assert check_seen("2601.00002v3", db_path=config["db_path"]) is False

    saved = tools.save_digest()

    assert saved["count"] == 1
    assert check_seen("2601.00001v1", db_path=config["db_path"]) is True
    assert check_seen("2601.00002v3", db_path=config["db_path"]) is False


def test_digest_write_failure_does_not_commit_seen_state(
    monkeypatch, config, fake_search, fake_summary
) -> None:
    _use_config(monkeypatch, config)

    def fail_write(self: Path, *_args: Any, **_kwargs: Any) -> int:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", fail_write)

    tools.get_new_papers("agents", max_results=1)
    result = tools.save_digest()

    assert "Failed to write digest" in result["error"]
    assert paper_count() == 1
    assert check_seen("2601.00001v1", db_path=config["db_path"]) is False

    # A retry after the disk recovers can still write the paper.
    monkeypatch.undo()
    _use_config(monkeypatch, config)
    monkeypatch.setattr(tools, "search_arxiv", lambda *a, **k: [])
    retry = tools.save_digest()
    assert retry["count"] == 1
    assert check_seen("2601.00001v1", db_path=config["db_path"]) is True


def test_empty_search_result_is_not_an_error(monkeypatch, config) -> None:
    _use_config(monkeypatch, config)
    monkeypatch.setattr(tools, "search_arxiv", lambda *a, **k: [])

    result = tools.get_new_papers("agents")

    assert result["new_in_this_call"] == 0
    assert result["run_total"] == 0
    assert result["errors"] == []


def test_seen_papers_are_skipped_without_summarizing(
    monkeypatch, config, fake_search, fake_summary
) -> None:
    _use_config(monkeypatch, config)
    mark_seen("2601.00001v1", "A Fixture Paper about Agents", db_path=config["db_path"])

    result = tools.get_new_papers("agents", max_results=1)

    assert result["new_in_this_call"] == 0
    assert result["skipped_seen"] == 1
    assert fake_summary == []


def test_duplicate_papers_are_not_added_to_the_run_twice(
    monkeypatch, config, fake_search, fake_summary
) -> None:
    _use_config(monkeypatch, config)

    first = tools.get_new_papers("agents", max_results=1)
    second = tools.get_new_papers("agents", max_results=1)

    assert first["new_in_this_call"] == 1
    assert second["new_in_this_call"] == 0
    assert second["skipped_in_run"] == 1
    assert second["run_total"] == 1
    assert len(fake_summary) == 1


def test_search_failure_returns_a_structured_error(monkeypatch, config) -> None:
    _use_config(monkeypatch, config)

    def failing_search(*_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
        raise ConnectionError("arXiv is down")

    monkeypatch.setattr(tools, "search_arxiv", failing_search)

    result = tools.get_new_papers("agents")

    assert result["new_in_this_call"] == 0
    assert result["errors"][0]["stage"] == "search"
    assert "arXiv is down" in result["errors"][0]["error"]


def test_save_digest_with_no_papers_is_a_skipped_result(monkeypatch, config) -> None:
    _use_config(monkeypatch, config)

    result = tools.save_digest()

    assert result["skipped"] is True
    assert "Nothing to save" in result["reason"]


def test_empty_summary_is_treated_as_a_failure(monkeypatch, config, fake_search) -> None:
    _use_config(monkeypatch, config)
    monkeypatch.setattr(
        tools,
        "summarize_paper",
        lambda *_args, **_kwargs: {"summary": "   ", "total_tokens": 1},
    )

    result = tools.get_new_papers("agents", max_results=1)

    assert result["new_in_this_call"] == 0
    assert result["errors"][0]["stage"] == "summarize"
    assert "empty summary" in result["errors"][0]["error"]
