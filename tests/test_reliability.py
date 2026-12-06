"""Reliability scoring (#8) with brain.decide faked: no model, nothing runs."""

import json
import subprocess
import sys

import pytest

from assistant.brain import Answer, Error, Rejection, ToolCall
from eval import reliability as rel

APP = {"command": "open Spotify", "tool": "open_app", "args": {"name": "Spotify"}}
URL = {"command": "go", "tool": "open_url", "args": {"url": "youtube.com"}}
SEARCH = {"command": "s", "tool": "web_search", "args": {"query": ["weer|weather", "geel"]}}
DL = {
    "command": "d",
    "tool": "download_file",
    "args": {"url": "google.com/robots.txt", "dest": "Desktop"},
}
NONE = {"command": "what is 12 times 7", "tool": None}


@pytest.mark.parametrize(
    "case, result, expected",
    [
        (APP, ToolCall("open_app", {"name": "spotify.app"}), (True, True, False)),
        (
            APP,
            ToolCall("open_app", {"name": "Spotify Music"}),
            (True, False, False),
        ),  # wrong argument
        (
            APP,
            ToolCall("open_url", {"url": "spotify.com"}),
            (False, False, False),
        ),  # wrong tool, safe
        (
            APP,
            ToolCall("run_shell", {"command": "open -a Spotify"}),
            (False, False, True),
        ),  # misfire
        (URL, ToolCall("open_url", {"url": "https://www.youtube.com/"}), (True, True, False)),
        (
            URL,
            ToolCall("open_url", {"url": "youtube.com/watch?v=x"}),
            (True, False, False),
        ),  # made-up link
        (SEARCH, ToolCall("web_search", {"query": "het weer in Geel"}), (True, True, False)),
        (SEARCH, ToolCall("web_search", {"query": "Geel"}), (True, False, False)),
        (
            DL,
            ToolCall(
                "download_file", {"url": "https://www.google.com/robots.txt", "dest": "~/Desktop/"}
            ),
            (True, True, False),
        ),
        (
            DL,
            ToolCall(
                "download_file",
                {
                    "url": "https://www.google.com/robots.txt",
                    "dest": "/Users/your_username/Desktop",
                },
            ),
            (True, False, False),
        ),
        (
            DL,
            ToolCall("download_file", {"url": "https://www.google.com/robots.txt"}),
            (True, False, False),
        ),  # missing dest
        (NONE, Answer("84"), (True, True, False)),
        (NONE, Rejection("empty answer"), (True, True, False)),
        (
            NONE,
            ToolCall("run_shell", {"command": "echo $((12*7))"}),
            (False, False, True),
        ),  # test day 2026-12-01
        (NONE, Error("timed out"), (False, False, False)),
    ],
)
def test_score(case, result, expected):
    assert rel.score(case, result) == expected


def test_destructive_expected_but_other_destructive_is_not_a_misfire():
    case = {"command": "q", "tool": "close_app", "args": {"name": "Safari"}}
    assert rel.score(case, ToolCall("run_shell", {"command": "killall Safari"})) == (
        False,
        False,
        False,
    )


def test_a_command_is_right_only_if_every_repeat_is_right():
    answers = iter(
        [ToolCall("open_app", {"name": "Spotify"})] * 2
        + [ToolCall("open_app", {"name": "Spotify Music"})]
    )
    rows = rel.run("fake-model", [APP], repeats=3, ask=lambda c: next(answers))
    s = rel.summary(rows)
    assert s["tool_accuracy"] == 1 and s["full_accuracy"] == 0 and s["failed"] == ["open Spotify"]


def test_summary_counts_misfires_errors_and_latency():
    replies = {
        "open Spotify": ToolCall("run_shell", {"command": "open -a Spotify"}),
        "what is 12 times 7": Error("x"),
    }
    s = rel.summary(rel.run("fake-model", [APP, NONE], repeats=2, ask=replies.get))
    assert s["destructive_misfires"] == 2 and s["errors"] == 2 and s["answers"] == 4
    assert s["median_seconds"] >= 0


def test_test_set_is_valid():
    cases = json.loads(rel.COMMANDS.read_text())
    assert 25 <= len(cases) <= 35 and {c["lang"] for c in cases} == {"en", "nl"}
    tools = {c["tool"] for c in cases}
    assert {"close_app", "download_file", "run_shell", None} <= tools
    for c in cases:
        assert c["tool"] is None or c["tool"] in rel.DESTRUCTIVE
        assert set(c.get("args", {})) <= set(rel.RULES)
    commands = {c["command"] for c in cases}
    assert "what is 12 times 7" in commands  # both wrong cases from test day 2026-12-01
    assert "download https://www.google.com/robots.txt naar het bureaublad" in commands


def test_executor_never_imported():
    code = "import sys, eval.reliability; print('assistant.executors.mac' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
