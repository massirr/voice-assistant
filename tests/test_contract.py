"""The tool contract (assistant/tools.json) stays valid for Ollama and the safety layer."""

import json
from pathlib import Path

TOOLS = json.loads((Path(__file__).parent.parent / "assistant" / "tools.json").read_text())

# The locked v1 contract (spec #6). Changing this dict is a contract change: PR label `contract`, both approve.
V1 = {
    "open_app": False,
    "open_url": False,
    "web_search": False,
    "close_app": True,
    "download_file": True,
    "run_shell": True,
}


def test_contract_is_locked_at_v1():
    # fails on any added, removed or renamed tool, or a flipped destructive flag (hard rule 2)
    assert {t["function"]["name"]: t["destructive"] for t in TOOLS} == V1
    assert len(TOOLS) == len(V1)  # no duplicate names hiding behind the dict


def test_every_tool_is_ollama_format_plus_destructive():
    for tool in TOOLS:
        name = tool["function"]["name"]
        assert set(tool) == {"type", "destructive", "function"}, name
        assert tool["type"] == "function", name
        assert isinstance(tool["destructive"], bool), name
        assert set(tool["function"]) == {"name", "description", "parameters"}, name
        assert tool["function"]["description"].strip(), name
        params = tool["function"]["parameters"]
        assert set(params) == {"type", "properties", "required"}, name
        assert params["type"] == "object", name
        assert params["required"], name
        assert set(params["required"]) <= set(params["properties"]), name
        for arg, spec in params["properties"].items():
            assert spec["type"] == "string" and spec["description"].strip(), f"{name}.{arg}"


def test_macos_only_wording():
    text = json.dumps(TOOLS).lower()
    for word in ("windows", "powershell", "notepad"):
        assert word not in text, word
