"""
SQLite memory for the agent.

We store papers the agent has already shown the user.
This prevents repeated results across runs.

Seen state is only written after a digest has been written successfully.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_VERSION_SUFFIX = re.compile(r"v\d+$")


def utc_today() -> str:
    """Return the current UTC date as YYYY-MM-DD."""
    return datetime.now(UTC).date().isoformat()


def strip_version(arxiv_id: str) -> str:
    """
    Remove the version suffix from an arXiv ID.

    Example: "2610.03715v1" -> "2610.03715"
    Example: "cs.AI/0601001v2" -> "cs.AI/0601001"
    """
    return _VERSION_SUFFIX.sub("", arxiv_id.strip())


def _get_connection(db_path: str) -> sqlite3.Connection:
    """
    Open a connection and make sure the schema exists.

    We use CREATE TABLE IF NOT EXISTS so this is safe to call often.
    """
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS seen_papers (
            arxiv_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            first_seen DATE NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def check_seen(arxiv_id: str, db_path: str = "data/memory.db") -> bool:
    """
    Return True if the paper has been seen before.
    """
    clean_id = strip_version(arxiv_id)
    conn = _get_connection(db_path)
    try:
        cur = conn.execute(
            "SELECT 1 FROM seen_papers WHERE arxiv_id = ?",
            (clean_id,),
        )
        return cur.fetchone() is not None
    finally:
        conn.close()


def mark_seen(
    arxiv_id: str,
    title: str,
    db_path: str = "data/memory.db",
) -> None:
    """
    Store a paper as seen. Safe to call twice.

    INSERT OR IGNORE keeps the original first_seen date
    if the row already exists.
    """
    mark_seen_many([{"id": arxiv_id, "title": title}], db_path=db_path)


def mark_seen_many(
    papers: list[dict[str, Any]],
    db_path: str = "data/memory.db",
) -> int:
    """
    Store several papers as seen in one transaction.

    Returns the number of papers passed in. If anything fails, the
    transaction is rolled back and no partial state is committed.
    """
    if not papers:
        return 0

    rows = [
        (
            strip_version(str(paper["id"])),
            str(paper.get("title") or ""),
            utc_today(),
        )
        for paper in papers
    ]

    conn = _get_connection(db_path)
    try:
        with conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO seen_papers (arxiv_id, title, first_seen)
                VALUES (?, ?, ?)
                """,
                rows,
            )
        return len(rows)
    finally:
        conn.close()


def count_seen(db_path: str = "data/memory.db") -> int:
    """Return the number of papers in memory. Useful for tests."""
    conn = _get_connection(db_path)
    try:
        cur = conn.execute("SELECT COUNT(*) FROM seen_papers")
        return int(cur.fetchone()[0])
    finally:
        conn.close()
