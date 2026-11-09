"""The tool contract (assistant/tools.json) stays valid for Ollama and the safety layer."""
import json
from pathlib import Path

TOOLS = json.loads((Path(__file__).parent.parent / "assistant" / "tools.json").read_text())


def test_every_tool_is_an_ollama_function_with_a_destructive_flag():
    for tool in TOOLS:
        assert tool["type"] == "function"
        assert isinstance(tool["destructive"], bool), tool["function"]["name"]
        assert tool["function"]["description"]
        assert tool["function"]["parameters"]["type"] == "object"


def test_tool_names_are_unique():
    names = [t["function"]["name"] for t in TOOLS]
    assert len(names) == len(set(names))


def test_required_arguments_exist_in_properties():
    for tool in TOOLS:
        params = tool["function"]["parameters"]
        assert set(params.get("required", [])) <= set(params["properties"]), tool["function"]["name"]


def test_run_shell_is_destructive():
    # ponytail: hard rule 2 in CLAUDE.md; the most dangerous tool must never lose its flag
    assert next(t for t in TOOLS if t["function"]["name"] == "run_shell")["destructive"] is True
