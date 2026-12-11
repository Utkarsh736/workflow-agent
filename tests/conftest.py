from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def reset_run_state() -> None:
    """Keep the process-local run store isolated between tests."""
    from agent.sessions import reset_run

    reset_run()
    yield
    reset_run()


@pytest.fixture
def arxiv_feed_xml() -> bytes:
    """A deterministic arXiv Atom feed. Tests never call the live API."""
    return (FIXTURES_DIR / "arxiv_feed.xml").read_bytes()


@pytest.fixture
def sample_papers() -> list[dict]:
    return [
        {
            "id": "2601.00001v1",
            "title": "A Fixture Paper about Agents",
            "abstract": "A deterministic abstract about agents.",
            "published": "2026-01-01",
            "url": "http://arxiv.org/abs/2601.00001v1",
            "authors": ["Ada Lovelace"],
            "summary": "- Agents use tools.\n- The fixture is deterministic.",
            "tokens": 10,
        },
        {
            "id": "2601.00002v3",
            "title": "A Second Fixture Paper about Evaluations",
            "abstract": "A deterministic abstract about evaluations.",
            "published": "2026-01-01",
            "url": "http://arxiv.org/abs/2601.00002v3",
            "authors": ["Grace Hopper"],
            "summary": "- Evaluations need golden data.",
            "tokens": 8,
        },
    ]
