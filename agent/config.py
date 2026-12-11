"""
Load configuration.

Order of precedence:
1. CLI arguments (highest)
2. WORKFLOW_AGENT_* environment variables
3. config.yaml
4. Hard-coded defaults (lowest)

This is a common pattern. It lets you set defaults once
and override them for one run.
"""

import argparse
import os
from pathlib import Path

import yaml

DEFAULTS = {
    "topics": ["agents"],
    "max_results_per_topic": 5,
    "digest_dir": "digest",
    "db_path": "data/memory.db",
    "llm_model": "qwen/qwen3.8-27b",
    "llm_max_tokens": 300,
    "llm_temperature": 0.2,
    "agent_max_tokens": 1024,
}

ENV_OVERRIDES = {
    "digest_dir": "WORKFLOW_AGENT_DIGEST_DIR",
    "db_path": "WORKFLOW_AGENT_DB_PATH",
    "llm_model": "WORKFLOW_AGENT_LLM_MODEL",
}


def load_config(cli_args: argparse.Namespace | None = None) -> dict:
    """
    Load config from config.yaml, then override with CLI args.
    """
    config = dict(DEFAULTS)

    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            file_config = yaml.safe_load(f) or {}
        config.update(file_config)

    for key, env_name in ENV_OVERRIDES.items():
        value = os.environ.get(env_name)
        if value:
            config[key] = value

    if cli_args is not None:
        if getattr(cli_args, "topics", None):
            config["topics"] = cli_args.topics
        if getattr(cli_args, "max_results", None):
            config["max_results_per_topic"] = cli_args.max_results
        for key in ("db_path", "digest_dir", "llm_model"):
            value = getattr(cli_args, key, None)
            if value:
                config[key] = value

    return config


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="workflow-agent")
    parser.add_argument(
        "--topics",
        type=str,
        help="Comma-separated topics. Overrides config.yaml.",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        help="Max results per topic. Overrides config.yaml.",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        help="SQLite seen-paper database path. Overrides config.yaml.",
    )
    parser.add_argument(
        "--digest-dir",
        type=str,
        help="Directory for Markdown digests. Overrides config.yaml.",
    )
    parser.add_argument(
        "--model",
        dest="llm_model",
        type=str,
        help="Groq model name. Overrides config.yaml.",
    )
    args = parser.parse_args()
    if args.topics:
        args.topics = [t.strip() for t in args.topics.split(",")]
    return args
