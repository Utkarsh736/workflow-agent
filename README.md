# workflow-agent

An AI agent that automates a boring, painful workflow.

This is a learning project for AI engineering.
The goal is to build one agent and add one production layer at a time.

Current status: **Phase 1 complete.**

## What it does

Every day, you want to know what is new on arXiv in AI.
The agent:
1. Searches arXiv for topics you care about.
2. Filters out papers it has shown you before.
3. Summarizes each new paper in 2–3 bullets.
4. Writes a Markdown digest file.

You talk to the agent in plain English.
The agent decides which tools to call.

## Demo

[![asciicast](https://asciinema.org/a/1267583.svg)](https://asciinema.org/a/1267583)

Record it yourself:

```bash
asciinema rec demo/workflow-agent-demo.cast -c "bash demo/run-demo.sh"
```

The demo uses a temporary database and digest directory, so it never deletes
your local `data/memory.db`.

## Quick start

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
# Open .env and add your GROQ_API_KEY
uv run run_agent.py "Find new papers on 'agents' and 'evals'. Save a digest."
```

Open the most recent digest:

```bash
cat "$(ls -t digest/*.md | head -n 1)"
```

## Development

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy agent
```

CI runs the same commands on every pull request. Tests use a scripted fake LLM
and a static arXiv Atom fixture, so they need no API key and no network access.

## Architecture

```
User message
    ↓
Agent loop (agent/loop.py)
    ↓
Groq decides which tools to call
    ↓
┌──────────────────┬───────────────────┐
│ get_new_papers   │ save_digest       │
│ - arXiv search   │ - renders Markdown│
│ - filter seen    │ - merges same-day │
│ - summarize      │ - atomic write    │
│ - add to run     │                   │
└──────────────────┴───────────────────┘
    ↓
Run store (agent/sessions.py)       Seen-paper memory (data/memory.db)
    ↓                                      ↑
Digest file (digest/YYYY-MM-DD.md) ────────┘
                              commit seen state after a successful write
```

There are two kinds of memory, and they are intentionally different:

- **Seen-paper memory is persistent.** SQLite at `data/memory.db` remembers
  paper IDs across runs so you are not shown the same paper twice.
- **The run store is process-local.** `agent/sessions.py` holds the papers for
  the current digest run. It is lost on restart, which is fine for Phase 1.

## Tools the agent can call

| Tool | What it does |
|---|---|
| `get_new_papers(topic, max_results)` | Search arXiv, filter seen, summarize, add to run |
| `save_digest()` | Write a Markdown digest for the current run |

A summary failure is returned as a structured error for that paper. The papers
that were summarized successfully stay in the run, and seen state is only
committed after the digest write succeeds.

## Design choices

### arXiv API over scraping
The API is free, official, and needs no auth.
Scraping breaks when the site changes.

### SQLite over a vector database for memory
Phase 1 only needs "have I seen this paper ID before?"
That is a lookup, not a semantic search.
SQLite is simpler and has no extra dependencies.

### Groq with `qwen/qwen3.8-27b`
Groq supports tool calling and OpenAI-compatible streaming.
The model is small, fast, and non-reasoning.
Summarization does not need a reasoning model.
Gemini also supports tool calling, but Phase 1 keeps one provider.

### One retry layer and explicit timeouts
The Groq SDK's internal retries are disabled; `agent/llm.py` owns retries and
backoff. The arXiv client also has its retries disabled, so the shared rate
limiter is the only throttle. Both clients use explicit timeouts.

### Run-scoped store instead of session handles
See `notes/session-design.md`.
This is a design lesson worth reading.

### Streaming summarizer
The summarizer prints tokens as they arrive.
The agent feels alive. The demo is convincing.
A stream that fails after partial output raises an error; partial text is never
saved as a valid summary.
See `notes/streaming.md`.

### Same-day digests merge
Repeated runs on the same UTC date merge by arXiv ID or URL instead of
overwriting the earlier file. Writes use a temporary file plus `os.replace`,
and paper metadata is escaped so it cannot inject headings or links.

### Rate limiting from day one
arXiv allows 1 request every 3 seconds.
Groq has per-minute limits.
Both are respected in code.

## Known limitations

- **Query precision is low.** `cat:cs.AI AND quantization` matches papers
  that mention quantization once. Phase 2 will improve this.
- **The run store is process-local.** The current digest run is lost on
  restart. Phase 3 will persist runs.
- **No model-quality evals yet.** Unit tests exist; Phase 2 will add a golden
  test set for summaries.
- **No cost tracking yet.** Phase 3 will add budgets.

## Project structure

```
workflow-agent/
├── agent/
│   ├── config.py        # config, env overrides, CLI override
│   ├── digest.py        # render, merge, atomic digest writes
│   ├── llm.py           # Groq client (chat and chat_stream)
│   ├── loop.py          # the agent loop
│   ├── memory.py        # persistent SQLite seen-paper store
│   ├── prompts.py       # prompt templates
│   ├── sessions.py      # process-local run store
│   ├── tool_schemas.py  # JSON schemas for tool calling
│   └── tools.py         # all tools
├── demo/                # demo script and recording
├── digest/              # output files (ignored by git)
├── notes/               # design writeups
├── scripts/
│   └── list_models.py   # print available Groq models
├── tests/               # unit tests and fixtures
├── .env.example
├── config.yaml
├── run_agent.py         # main entry point
└── run_test.py          # direct tool test (no agent loop)
```

## Phases

1. **Agent core** — current, complete.
2. Evals, safety, observability.
3. Cost, routing, reliability.
4. Deploy and ops.
5. Present.

## License

MIT
