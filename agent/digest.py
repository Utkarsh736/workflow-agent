"""
Render and write Markdown digests.

Digest writes are deliberately boring:
- one file per UTC date;
- a JSON sidecar merges papers from repeated runs on the same date by ID/URL;
- writes go to a temporary file and are swapped in with ``os.replace``;
- titles and summaries are escaped so paper metadata cannot inject Markdown.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from agent.memory import strip_version, utc_today

_INDEX_DIRNAME = ".digest-index"
_ESCAPE_CHARACTERS = frozenset("\\`*_{}[]<>()#!|~")


def resolve_digest_dir(path: str | Path) -> Path:
    """
    Resolve the digest directory and make sure it is a usable directory.

    Raising for a file path is better than silently writing somewhere the
    caller did not expect.
    """
    resolved = Path(path).expanduser().resolve()
    if resolved.exists() and not resolved.is_dir():
        raise ValueError(f"Digest path is not a directory: {resolved}")
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def _single_line(text: Any) -> str:
    """Collapse all whitespace, including newlines, into single spaces."""
    return " ".join(str(text or "").split())


def escape_markdown(text: Any) -> str:
    """
    Escape inline Markdown so metadata cannot create headings or links.

    This is intentionally conservative. It does not try to preserve
    emphasis; predictable structure matters more than pretty titles.
    """
    line = _single_line(text)
    return "".join(f"\\{char}" if char in _ESCAPE_CHARACTERS else char for char in line)


def _render_summary(summary: Any) -> str:
    """Render every non-empty summary line as an escaped bullet."""
    bullets: list[str] = []
    for raw_line in str(summary or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line[:2] in {"- ", "* ", "+ "}:
            line = line[2:].strip()
        elif line[0] in {"-", "*", "+"}:
            line = line[1:].strip()
        if line:
            bullets.append(f"- {escape_markdown(line)}")

    if not bullets:
        bullets.append("- (no summary)")
    return "\n".join(bullets)


def render_digest(papers: list[dict[str, Any]], date_str: str) -> str:
    """Render one complete digest document."""
    lines: list[str] = [
        f"# arXiv Digest — {escape_markdown(date_str)}",
        "",
        f"{len(papers)} new papers.",
        "",
    ]

    for paper in papers:
        lines.append(f"## {escape_markdown(paper.get('title') or 'Untitled paper')}")
        lines.append("")
        lines.append(f"- URL: {escape_markdown(paper.get('url'))}")
        lines.append(f"- Published: {escape_markdown(paper.get('published'))}")

        authors = paper.get("authors") or []
        if authors:
            lines.append(f"- Authors: {escape_markdown(', '.join(map(str, authors)))}")

        lines.append("")
        lines.append(_render_summary(paper.get("summary")))
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _paper_key(paper: dict[str, Any]) -> str:
    raw_key = paper.get("id") or paper.get("url") or paper.get("title") or ""
    return strip_version(_single_line(raw_key))


def merge_papers(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Merge paper lists by ID or URL, preserving the first occurrence.

    Incoming fields fill gaps but never replace a non-empty existing value,
    so a repeated same-day run is idempotent.
    """
    merged: list[dict[str, Any]] = []
    positions: dict[str, int] = {}

    for paper in [*existing, *incoming]:
        key = _paper_key(paper)
        if not key:
            continue

        if key not in positions:
            positions[key] = len(merged)
            merged.append(dict(paper))
            continue

        current = merged[positions[key]]
        for field, value in paper.items():
            if field not in current or current[field] in (None, "", []):
                current[field] = value

    return merged


def _index_path(directory: Path, date_str: str) -> Path:
    return directory / _INDEX_DIRNAME / f"{date_str}.json"


def load_index(directory: Path, date_str: str) -> list[dict[str, Any]]:
    """Load the merge index for a date. A missing index is an empty list."""
    path = _index_path(directory, date_str)
    if not path.exists():
        return []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict)]


def atomic_write_text(path: Path, text: str) -> None:
    """Write text to a temporary file and atomically replace the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    temp_path = Path(temp_name)

    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise


def write_digest(
    papers: list[dict[str, Any]],
    digest_dir: str | Path,
    date_str: str | None = None,
) -> dict[str, Any]:
    """
    Merge papers into the digest for one UTC date and write it atomically.

    Returns a small result dictionary. Raises if the write fails; the caller
    must not commit seen state in that case.
    """
    if not papers:
        return {
            "skipped": True,
            "reason": "No new papers in this run. Nothing to save.",
        }

    directory = resolve_digest_dir(digest_dir)
    digest_date = date_str or utc_today()

    existing = load_index(directory, digest_date)
    merged = merge_papers(existing, papers)
    markdown = render_digest(merged, digest_date)
    index_json = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"

    # Write the index first. If the Markdown write fails, the next attempt
    # can rebuild the complete document from the index.
    atomic_write_text(_index_path(directory, digest_date), index_json)
    out_path = directory / f"{digest_date}.md"
    atomic_write_text(out_path, markdown)

    return {
        "path": str(out_path),
        "count": len(merged),
        "new_in_digest": len(merged) - len(existing),
        "date": digest_date,
    }
