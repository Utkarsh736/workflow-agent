from __future__ import annotations

from agent.memory import check_seen, count_seen, mark_seen, strip_version


def test_strip_version_handles_modern_and_legacy_ids() -> None:
    assert strip_version("2601.00001v1") == "2601.00001"
    assert strip_version("2601.00001v12") == "2601.00001"
    assert strip_version("cs.AI/0601001v2") == "cs.AI/0601001"
    assert strip_version("2601.00001") == "2601.00001"


def test_mark_seen_is_idempotent(tmp_path) -> None:
    db_path = str(tmp_path / "memory.db")

    assert check_seen("2601.00001v1", db_path=db_path) is False

    mark_seen("2601.00001v1", "First title", db_path=db_path)
    mark_seen("2601.00001v2", "Updated title", db_path=db_path)

    assert check_seen("2601.00001v3", db_path=db_path) is True
    assert count_seen(db_path=db_path) == 1


def test_mark_seen_creates_parent_directory(tmp_path) -> None:
    db_path = str(tmp_path / "nested" / "data" / "memory.db")

    mark_seen("2601.00001v1", "A title", db_path=db_path)

    assert check_seen("2601.00001v1", db_path=db_path) is True
