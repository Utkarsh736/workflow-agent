from __future__ import annotations

import argparse
from pathlib import Path

from agent.config import DEFAULTS, load_config


def test_load_config_uses_defaults_without_a_file(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    config = load_config()

    assert config == DEFAULTS


def test_load_config_reads_yaml_and_cli_overrides(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text(
        "topics:\n  - from-yaml\nmax_results_per_topic: 7\ndb_path: custom/memory.db\n",
        encoding="utf-8",
    )

    config = load_config()

    assert config["topics"] == ["from-yaml"]
    assert config["max_results_per_topic"] == 7
    assert config["db_path"] == "custom/memory.db"

    cli = argparse.Namespace(topics=["from-cli"], max_results=2)
    overridden = load_config(cli)

    assert overridden["topics"] == ["from-cli"]
    assert overridden["max_results_per_topic"] == 2


def test_environment_overrides_yaml(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text("db_path: file/memory.db\n", encoding="utf-8")
    monkeypatch.setenv("WORKFLOW_AGENT_DB_PATH", "env/memory.db")
    monkeypatch.setenv("WORKFLOW_AGENT_DIGEST_DIR", "env-digests")
    monkeypatch.setenv("WORKFLOW_AGENT_LLM_MODEL", "env-model")

    config = load_config()

    assert config["db_path"] == "env/memory.db"
    assert config["digest_dir"] == "env-digests"
    assert config["llm_model"] == "env-model"


def test_cli_paths_override_environment(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WORKFLOW_AGENT_DB_PATH", "env/memory.db")
    cli = argparse.Namespace(
        topics=None,
        max_results=None,
        db_path="cli/memory.db",
        digest_dir="cli-digests",
        llm_model="cli-model",
    )

    config = load_config(cli)

    assert config["db_path"] == "cli/memory.db"
    assert config["digest_dir"] == "cli-digests"
    assert config["llm_model"] == "cli-model"


def test_load_config_does_not_leak_between_calls(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text("topics:\n  - first\n", encoding="utf-8")

    first = load_config()
    first["topics"].append("mutated")

    second = load_config()

    assert second["topics"] == ["first"]


def test_config_defaults_are_not_the_config_file_path() -> None:
    assert Path(DEFAULTS["db_path"]).name == "memory.db"
    assert DEFAULTS["digest_dir"] == "digest"
