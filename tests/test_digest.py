from __future__ import annotations

from pathlib import Path

import pytest

from agent import digest
from agent.digest import (
    merge_papers,
    render_digest,
    resolve_digest_dir,
    write_digest,
)


def _paper(paper_id: str, title: str, summary: str = "- A summary.") -> dict:
    return {
        "id": paper_id,
        "title": title,
        "url": f"http://arxiv.org/abs/{paper_id}",
        "published": "2026-01-01",
        "authors": ["Ada Lovelace"],
        "summary": summary,
    }


def test_render_escapes_titles_and_summaries() -> None:
    papers = [
        _paper(
            "2601.00001v1",
            "# Heading [link](http://evil.example)\nnext",
            "## injected heading\nSee [here](http://evil.example)\n- A real bullet.",
        )
    ]

    markdown = render_digest(papers, "2026-01-01")

    assert "## \\# Heading \\[link\\]\\(http://evil.example\\) next" in markdown
    assert "\n## injected heading" not in markdown
    assert "- \\#\\# injected heading" in markdown
    assert "- See \\[here\\]\\(http://evil.example\\)" in markdown
    assert "- A real bullet." in markdown


def test_merge_papers_uses_id_and_url_and_keeps_first_values() -> None:
    first = _paper("2601.00001v1", "First title")
    second = {
        "id": "2601.00001v2",
        "url": "http://arxiv.org/abs/2601.00001v2",
        "title": "Duplicate with a new version",
    }

    merged = merge_papers([first], [second])

    assert len(merged) == 1
    assert merged[0]["title"] == "First title"


def test_same_day_runs_merge_instead_of_overwriting(tmp_path) -> None:
    first = _paper("2601.00001v1", "First paper")
    second = _paper("2601.00002v1", "Second paper")

    first_result = write_digest([first], tmp_path, date_str="2026-01-01")
    second_result = write_digest([second], tmp_path, date_str="2026-01-01")

    markdown = Path(first_result["path"]).read_text(encoding="utf-8")

    assert first_result["count"] == 1
    assert second_result["count"] == 2
    assert second_result["new_in_digest"] == 1
    assert markdown.count("## First paper") == 1
    assert markdown.count("## Second paper") == 1
    assert markdown.count("http://arxiv.org/abs/2601.00001v1") == 1


def test_repeating_the_same_paper_is_idempotent(tmp_path) -> None:
    paper = _paper("2601.00001v1", "Only paper")

    write_digest([paper], tmp_path, date_str="2026-01-01")
    result = write_digest([paper], tmp_path, date_str="2026-01-02")

    assert result["count"] == 1
    first = (tmp_path / "2026-01-01.md").read_text(encoding="utf-8")
    second = (tmp_path / "2026-01-02.md").read_text(encoding="utf-8")
    assert first.count("## Only paper") == 1
    assert second.count("## Only paper") == 1


def test_atomic_write_failure_does_not_publish_a_partial_file(tmp_path, monkeypatch) -> None:
    def fail_replace(*_args, **_kwargs) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(digest.os, "replace", fail_replace)

    with pytest.raises(OSError, match="replace failed"):
        write_digest([_paper("2601.00001v1", "Paper")], tmp_path, date_str="2026-01-01")

    assert not (tmp_path / "2026-01-01.md").exists()
    assert not list(tmp_path.rglob("*.tmp"))


def test_write_digest_skips_empty_input(tmp_path) -> None:
    result = write_digest([], tmp_path)

    assert result["skipped"] is True
    assert "Nothing to save" in result["reason"]


def test_resolve_digest_dir_rejects_a_file(tmp_path) -> None:
    target = tmp_path / "digest"
    target.write_text("not a directory", encoding="utf-8")

    with pytest.raises(ValueError, match="not a directory"):
        resolve_digest_dir(target)


def test_write_digest_uses_utc_date_by_default(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(digest, "utc_today", lambda: "2030-05-06")

    result = write_digest([_paper("2601.00001v1", "Paper")], tmp_path)

    assert result["date"] == "2030-05-06"
    assert (tmp_path / "2030-05-06.md").exists()
