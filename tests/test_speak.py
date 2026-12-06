"""Speaking the result (#4) with `say` faked: nothing is really spoken, no model, nothing runs."""

import builtins
import subprocess

import pytest

from assistant import __main__ as cli
from assistant import speak
from assistant.brain import Answer, ToolCall

VOICES = "Samantha            en_US    # Hello!\nXander              nl_NL    # Hallo!\nBad News            en_US    # x\n"


@pytest.fixture
def say(monkeypatch):
    """Fake subprocess.run for speak: answers `say -v ?`, records every spoken text, can be made to fail."""
    state = {"spoken": [], "calls": [], "events": [], "fail": False}

    def fake_run(cmd, **kw):
        state["calls"].append(cmd)
        if cmd == ["say", "-v", "?"]:
            return subprocess.CompletedProcess(cmd, 0, stdout=VOICES)
        if state["fail"]:
            raise FileNotFoundError("say")
        state["spoken"].append(cmd[-1])
        state["events"].append(("spoken", cmd[-1]))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(speak.subprocess, "run", fake_run)
    monkeypatch.delenv("ASSISTANT_VOICE", raising=False)
    return state


def test_result_is_spoken(chain, say):
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    chain["keys"] = ["open Calculator"]
    cli.main(["--speak"])
    assert say["spoken"] == ["did open_app"]


def test_answer_and_not_run_are_spoken_and_question_comes_before_typing(chain, say, monkeypatch):
    chain["replies"]["hi"] = Answer("Hello!")
    chain["replies"]["quit Calculator"] = ToolCall("close_app", {"name": "Calculator"})
    chain["keys"] = ["hi", "quit Calculator", "no"]
    keyboard = builtins.input  # the chain's fake keyboard

    def typed(prompt=""):
        say["events"].append(("typed", prompt))
        return keyboard(prompt)

    monkeypatch.setattr(builtins, "input", typed)
    cli.main(["--speak"])
    question = 'close_app: name = "Calculator"? yes/no '
    assert say["events"].index(("spoken", question)) < say["events"].index(("typed", question))
    assert say["spoken"] == ["Hello!", question, cli.NOT_RUN]
    assert chain["ran"] == []


def test_long_text_is_cut_but_printed_in_full(chain, say, capsys):
    long = "x" * 1000
    chain["replies"]["ls"] = Answer(long)
    chain["keys"] = ["ls"]
    cli.main(["--speak"])
    assert say["spoken"] == ["x" * speak.LIMIT + "... " + speak.MORE]
    assert long in capsys.readouterr().out


def test_long_confirm_question_is_spoken_in_full(chain, say):
    command = "echo " + "a" * 500
    chain["replies"]["long"] = ToolCall("run_shell", {"command": command})
    chain["keys"] = ["long", "no"]
    cli.main(["--speak"])
    assert command in say["spoken"][0] and speak.MORE not in say["spoken"][0]
    assert chain["ran"] == []


def test_say_failure_warns_once_and_loop_continues(chain, say, capsys):
    say["fail"] = True
    chain["replies"]["a"] = Answer("one")
    chain["replies"]["b"] = Answer("two")
    chain["keys"] = ["a", "b"]
    cli.main(["--speak"])
    captured = capsys.readouterr()
    assert captured.err.count("warning: speech off") == 1
    assert "one" in captured.out and "two" in captured.out


def test_without_speak_say_is_never_called(chain, say):
    chain["replies"]["hi"] = Answer("Hello!")
    chain["keys"] = ["hi"]
    cli.main([])
    assert say["calls"] == []


def test_text_is_a_list_argument_after_double_dash(say, monkeypatch):
    monkeypatch.setenv("ASSISTANT_VOICE", "Xander")
    speak.speak("-v Evil; rm -rf ~")
    assert say["calls"][-1] == ["say", "-v", "Xander", "--", "-v Evil; rm -rf ~"]


@pytest.mark.parametrize(
    "voice, ok", [(None, True), ("Xander", True), ("Bad News", True), ("Doesnotexist", False)]
)
def test_unknown_voice_is_caught_by_check(say, monkeypatch, capsys, voice, ok):
    if voice:
        monkeypatch.setenv("ASSISTANT_VOICE", voice)
    assert speak.check() is ok
    assert ("is not installed" in capsys.readouterr().err) is not ok
