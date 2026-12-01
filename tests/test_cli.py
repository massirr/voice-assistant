"""The demo-1 loop with brain, executor and keyboard faked: no model, nothing really runs (spec #10)."""

import json

import pytest

from assistant import __main__ as cli
from assistant import safety
from assistant.brain import Error, ToolCall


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


def test_safe_call_runs_and_is_logged(chain):
    chain["replies"]["open Safari"] = ToolCall("open_app", {"name": "Safari"})
    chain["keys"] = ["open Safari"]
    cli.main()
    assert [c.name for c in chain["ran"]] == ["open_app"]
    [entry] = chain["logged"]()
    assert entry["tool"] == "open_app" and entry["confirmed"] is None
    assert entry["result"] == "did open_app"


def test_destructive_no_never_runs(chain):
    chain["replies"]["quit Safari"] = ToolCall("close_app", {"name": "Safari"})
    chain["keys"] = ["quit Safari", "no"]
    cli.main()
    assert chain["ran"] == []
    assert 'close_app: name = "Safari"? yes/no ' in chain["prompts"]
    [entry] = chain["logged"]()
    assert entry["confirmed"] is False and entry["result"] == cli.NOT_RUN


def test_destructive_yes_runs(chain):
    chain["replies"]["quit Safari"] = ToolCall("close_app", {"name": "Safari"})
    chain["keys"] = ["quit Safari", "yes"]
    cli.main()
    assert [c.name for c in chain["ran"]] == ["close_app"]
    assert chain["logged"]()[0]["confirmed"] is True


def test_brain_error_keeps_loop_going(chain, capsys):
    chain["replies"]["x"] = Error("Ollama not reachable")
    chain["replies"]["open Safari"] = ToolCall("open_app", {"name": "Safari"})
    chain["keys"] = ["x", "open Safari"]
    cli.main()
    assert "Ollama not reachable" in capsys.readouterr().out
    assert [c.name for c in chain["ran"]] == ["open_app"]


def test_executor_failure_is_printed_logged_and_loop_continues(chain, monkeypatch, capsys):
    monkeypatch.setattr(cli, "run", lambda call: (False, "could not open 'Nope'"))
    chain["replies"]["open Nope"] = ToolCall("open_app", {"name": "Nope"})
    chain["replies"]["hi"] = Error("still here")
    chain["keys"] = ["open Nope", "hi"]
    cli.main()
    out = capsys.readouterr().out
    assert "could not open 'Nope'" in out and "still here" in out
    assert chain["logged"]()[0]["result"] == "could not open 'Nope'"


def test_quit_ends_before_later_lines(chain):
    chain["keys"] = ["quit", "open Safari"]
    cli.main()  # would KeyError in the fake brain if "open Safari" were read
    assert chain["ran"] == []
