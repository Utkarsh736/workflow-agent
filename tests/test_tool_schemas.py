from __future__ import annotations

from agent.tool_schemas import TOOL_REGISTRY, TOOLS


def test_tools_are_function_schemas_with_unique_names() -> None:
    names = [tool["function"]["name"] for tool in TOOLS]

    assert names == ["get_new_papers", "save_digest"]
    assert len(names) == len(set(names))
    assert all(tool["type"] == "function" for tool in TOOLS)


def test_registry_matches_the_declared_tools() -> None:
    assert set(TOOL_REGISTRY) == {"get_new_papers", "save_digest"}
    assert all(callable(fn) for fn in TOOL_REGISTRY.values())


def test_get_new_papers_schema_requires_topic() -> None:
    schema = TOOLS[0]["function"]["parameters"]

    assert schema["type"] == "object"
    assert schema["required"] == ["topic"]
    assert schema["properties"]["topic"]["type"] == "string"
    assert schema["properties"]["max_results"]["type"] == "integer"


def test_save_digest_schema_takes_no_arguments() -> None:
    schema = TOOLS[1]["function"]["parameters"]

    assert schema["type"] == "object"
    assert schema["properties"] == {}
    assert "required" not in schema
