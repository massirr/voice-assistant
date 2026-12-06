"""Shared fakes: the whole chain without a model, without running anything on the Mac."""

import json

import pytest

from assistant import __main__ as cli
from assistant import safety


@pytest.fixture
def chain(tmp_path, monkeypatch):
    """Fake brain (one reply per line), executor (records calls), keyboard (scripted lines), log in tmp."""
    state = {"replies": {}, "ran": [], "keys": [], "prompts": [], "log": tmp_path / "actions.jsonl"}
    monkeypatch.setattr(safety, "LOG", state["log"])
    monkeypatch.setattr(cli, "decide", lambda line: state["replies"][line])

    def fake_run(call):
        state["ran"].append(call)
        return True, f"did {call.name}"

    def fake_input(prompt=""):
        state["prompts"].append(prompt)
        if not state["keys"]:
            raise EOFError
        return state["keys"].pop(0)

    monkeypatch.setattr(cli, "run", fake_run)
    monkeypatch.setattr("builtins.input", fake_input)
    state["logged"] = lambda: [json.loads(x) for x in state["log"].read_text().splitlines()]
    return state
