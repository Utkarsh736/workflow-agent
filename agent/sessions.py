"""
In-memory session store for one agent run.

Design:
- There is one current run at a time.
- get_new_papers appends papers to the current run.
- save_digest reads the current run.
- Papers are only committed to persistent memory after save_digest succeeds.
- The model never sees a session_id. It cannot lose data.

This is process-local. If the process restarts, the run is lost.
That is fine for Phase 1. Phase 3 will persist runs.
"""

from __future__ import annotations

from typing import Any

from agent.memory import strip_version

_CURRENT_RUN: dict[str, dict[str, Any]] = {}


def _paper_key(paper: dict[str, Any]) -> str:
    raw_id = paper.get("id") or paper.get("url") or paper.get("title") or ""
    return strip_version(str(raw_id))


def reset_run() -> None:
    """Clear the current run. Call this at the start of each agent run."""
    _CURRENT_RUN.clear()


def add_papers(papers: list[dict[str, Any]]) -> int:
    """
    Append papers to the current run, ignoring duplicate IDs.

    Returns the new total count.
    """
    for paper in papers:
        key = _paper_key(paper)
        if key:
            _CURRENT_RUN.setdefault(key, paper)
    return len(_CURRENT_RUN)


def get_papers() -> list[dict[str, Any]]:
    """Return a shallow copy of the current run's papers."""
    return list(_CURRENT_RUN.values())


def paper_count() -> int:
    """Return how many papers are in the current run."""
    return len(_CURRENT_RUN)


def has_paper(arxiv_id: str) -> bool:
    """Return True if the paper is already waiting in the current run."""
    return strip_version(arxiv_id) in _CURRENT_RUN
