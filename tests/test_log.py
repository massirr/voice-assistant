"""safety.log_action into a temp folder, never the real logs/ (spec #2)."""

import json
from datetime import datetime

import pytest

from assistant import safety
from assistant.safety import log_action


@pytest.fixture
def log(tmp_path, monkeypatch):
    path = tmp_path / "logs" / "actions.jsonl"  # logs/ does not exist yet: log_action creates it
    monkeypatch.setattr(safety, "LOG", path)
    return path


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def test_one_call_one_line_with_every_field(log):
    log_action("open safari", "open_app", {"name": "Safari"}, None, "ok")
    (line,) = lines(log)
    assert set(line) == {"time", "transcript", "tool", "args", "confirmed", "result"}
    assert line["transcript"] == "open safari"
    assert line["tool"] == "open_app"
    assert line["args"] == {"name": "Safari"}
    assert line["confirmed"] is None
    assert line["result"] == "ok"
    assert datetime.fromisoformat(line["time"]).utcoffset() is not None  # local time with offset


def test_declined_call_is_logged(log):
    log_action("delete x", "run_shell", {"command": "rm -rf ~/x"}, False, "not run: declined")
    (line,) = lines(log)
    assert line["confirmed"] is False
    assert line["args"] == {"command": "rm -rf ~/x"}


def test_two_calls_two_lines_first_unchanged(log):
    log_action("a", "open_app", {"name": "Safari"}, None, "ok")
    first = log.read_text(encoding="utf-8")
    long = "x" * 2000
    log_action("b", "run_shell", {"command": long}, True, "done")
    text = log.read_text(encoding="utf-8")
    assert text.startswith(first)
    assert [x["transcript"] for x in lines(log)] == ["a", "b"]
    assert lines(log)[1]["args"]["command"] == long  # nothing shortened


def test_unwritable_log_warns_without_crash(tmp_path, monkeypatch, capsys):
    blocker = tmp_path / "logs"
    blocker.write_text("a file where the folder should be")
    monkeypatch.setattr(safety, "LOG", blocker / "actions.jsonl")
    log_action("a", "open_app", {"name": "Safari"}, None, "ok")
    assert "not logged" in capsys.readouterr().err
