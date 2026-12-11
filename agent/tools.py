"""
Tools for the workflow-agent.

Each tool is a plain Python function.
Each tool returns structured data.
Each tool is safe to call many times.
"""

from __future__ import annotations

import time
from typing import Any

import arxiv
import requests

from agent.config import load_config
from agent.digest import write_digest
from agent.llm import chat_stream
from agent.memory import check_seen, mark_seen_many
from agent.prompts import SUMMARIZE_SYSTEM, summarize_user
from agent.sessions import add_papers, get_papers, has_paper, reset_run

# --- Safety layer: rate limiter ---


class ArxivRateLimiter:
    """
    Enforce the arXiv API rate limit.

    arXiv allows 1 request every 3 seconds.
    We wait 3 seconds between requests.
    We never make parallel requests.
    """

    def __init__(self, min_interval_seconds: float = 3.0):
        self.min_interval = min_interval_seconds
        self.last_request_time: float = 0.0

    def wait(self) -> None:
        """Block until it is safe to make the next request."""
        now = time.monotonic()
        elapsed = now - self.last_request_time
        if elapsed < self.min_interval:
            sleep_time = self.min_interval - elapsed
            print(f"[rate-limit] waiting {sleep_time:.1f}s before next request")
            time.sleep(sleep_time)
        self.last_request_time = time.monotonic()


# One shared limiter for the whole process.
# This prevents parallel calls from different functions.
_limiter = ArxivRateLimiter(min_interval_seconds=3.0)

ARXIV_TIMEOUT_SECONDS = 30.0


class _TimeoutSession(requests.Session):
    """Requests session that always applies an explicit timeout."""

    def send(
        self,
        request: requests.PreparedRequest,
        **kwargs: Any,
    ) -> requests.Response:
        kwargs.setdefault("timeout", ARXIV_TIMEOUT_SECONDS)
        return super().send(request, **kwargs)


def _make_arxiv_client() -> arxiv.Client:
    """
    Build one arXiv client.

    Retries happen in ``_retry_with_backoff`` above, so the client's own
    retries are disabled. The client's sleep is disabled too: our shared
    rate limiter is the only throttle. A timeout bounds every request.
    """
    client = arxiv.Client(page_size=100, delay_seconds=0.0, num_retries=0)
    client._session = _TimeoutSession()
    return client


# --- Safety layer: retry with backoff ---


def _retry_with_backoff(func: Any, max_retries: int = 3) -> Any:
    """
    Call func. On HTTP 429, wait and retry.

    Backoff schedule: 30s, 60s, 120s.
    After max_retries, raise the error.
    """
    backoff_seconds = [30, 60, 120]
    for attempt in range(max_retries + 1):
        try:
            return func()
        except arxiv.HTTPError as e:
            if e.status != 429:
                raise
            if attempt == max_retries:
                raise
            wait = backoff_seconds[attempt]
            print(f"[backoff] HTTP 429. Waiting {wait}s. Attempt {attempt + 1}/{max_retries}.")
            time.sleep(wait)


# --- Tool 1: search_arxiv ---


def search_arxiv(topic: str, max_results: int = 5) -> list[dict[str, Any]]:
    """
    Search arXiv for recent papers on a topic.

    Args:
        topic: A search string. Example: "agents" or "transformer".
        max_results: Maximum number of papers to return. Default 5.

    Returns:
        A list of paper dictionaries. Each dictionary has:
        id, title, abstract, published, url, authors.
    """
    _limiter.wait()

    query = f"cat:cs.AI AND {topic}"

    def _do_search() -> list[dict[str, Any]]:
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )
        client = _make_arxiv_client()
        results = []
        for paper in client.results(search):
            results.append(
                {
                    "id": paper.entry_id.split("/")[-1],
                    "title": paper.title.strip(),
                    "abstract": paper.summary.strip()[:800],
                    "published": str(paper.published.date()),
                    "url": paper.entry_id,
                    "authors": [a.name for a in paper.authors],
                }
            )
        return results

    return _retry_with_backoff(_do_search)


# --- Tool 2: summarize_paper ---


def summarize_paper(
    title: str,
    abstract: str,
    model: str = "qwen/qwen3.8-27b",
    max_tokens: int = 300,
    temperature: float = 0.2,
    reasoning_effort: str | None = "none",
) -> dict[str, Any]:
    """
    Summarize one paper with the Groq LLM.

    Returns a dict with:
    - summary: the bullet text
    - input_tokens, output_tokens, total_tokens
    - model
    """
    result = chat_stream(
        system=SUMMARIZE_SYSTEM,
        user=summarize_user(title, abstract),
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
    )
    summary = result.text.strip()
    if not summary:
        raise RuntimeError("LLM returned an empty summary")
    return {
        "summary": summary,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "total_tokens": result.total_tokens,
        "model": result.model,
    }


# --- Agent-facing tools ---


def get_new_papers(topic: str, max_results: int = 5) -> dict[str, Any]:
    """
    Agent-facing tool.

    Search arXiv for a topic. Filter seen papers.
    Summarize each new paper. Append to the current run.
    Return a small summary (count and titles).

    A failure on one paper is reported in ``errors`` and does not
    discard the papers that were summarized successfully.
    """
    cfg = load_config()
    db_path = cfg["db_path"]

    try:
        papers = search_arxiv(topic, max_results=max_results)
    except Exception as e:
        return {
            "topic": topic,
            "new_in_this_call": 0,
            "run_total": len(get_papers()),
            "titles": [],
            "errors": [
                {
                    "stage": "search",
                    "error": f"{type(e).__name__}: {e}",
                }
            ],
        }

    new_papers: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    skipped_seen = 0
    skipped_in_run = 0

    for paper in papers:
        if check_seen(paper["id"], db_path=db_path):
            skipped_seen += 1
            continue

        if has_paper(paper["id"]):
            skipped_in_run += 1
            continue

        try:
            result = summarize_paper(
                title=paper["title"],
                abstract=paper["abstract"],
                model=cfg["llm_model"],
                max_tokens=cfg["llm_max_tokens"],
                temperature=cfg["llm_temperature"],
            )
            summary = str(result.get("summary") or "").strip()
            if not summary:
                raise RuntimeError("LLM returned an empty summary")
        except Exception as e:
            errors.append(
                {
                    "stage": "summarize",
                    "id": paper.get("id"),
                    "title": paper.get("title"),
                    "error": f"{type(e).__name__}: {e}",
                }
            )
            continue

        paper["summary"] = summary
        paper["tokens"] = result.get("total_tokens", 0)
        new_papers.append(paper)

    total = add_papers(new_papers)

    return {
        "topic": topic,
        "new_in_this_call": len(new_papers),
        "run_total": total,
        "titles": [p["title"] for p in new_papers],
        "skipped_seen": skipped_seen,
        "skipped_in_run": skipped_in_run,
        "errors": errors,
    }


def save_digest() -> dict[str, Any]:
    """
    Agent-facing tool.

    Write a Markdown digest for all papers collected in the current run.

    Seen state is committed only after the digest file has been written
    successfully. If the write fails, the papers stay in the run and can
    be retried.
    """
    papers = get_papers()
    if not papers:
        return {
            "skipped": True,
            "reason": "No new papers in this run. Nothing to save.",
        }

    cfg = load_config()

    try:
        result = write_digest(papers, cfg["digest_dir"])
    except Exception as e:
        return {
            "error": f"Failed to write digest: {type(e).__name__}: {e}",
            "count": 0,
        }

    try:
        mark_seen_many(papers, db_path=cfg["db_path"])
    except Exception as e:
        return {
            "error": f"Digest written, but failed to commit seen state: {type(e).__name__}: {e}",
            "count": result.get("count", len(papers)),
            "path": result.get("path"),
        }

    reset_run()

    return result
