"""safety.confirm with a fake ask: no model, no user (spec #1)."""

import pytest

from assistant.brain import ToolCall
from assistant.safety import confirm


class FakeAsk:
    """Replays one answer (or raises it) and records every question."""

    def __init__(self, answer):
        self.answer, self.questions = answer, []

    def __call__(self, question):
        self.questions.append(question)
        if isinstance(answer := self.answer, BaseException):
            raise answer
        return answer


SHELL = ToolCall("run_shell", {"command": "rm -rf ~/x"})


@pytest.mark.parametrize("name", ["open_app", "open_url", "web_search"])
def test_safe_tool_runs_without_asking(name):
    ask = FakeAsk("no")
    assert confirm(ToolCall(name, {"x": "y"}), ask)
    assert ask.questions == []


def test_unknown_tool_is_never_approved():
    ask = FakeAsk("yes")
    assert not confirm(ToolCall("format_disk", {}), ask)
    assert ask.questions == []


@pytest.mark.parametrize("answer", ["yes", "y", "YES", " Y ", "Yes\n"])
def test_clear_yes_approves(answer):
    assert confirm(SHELL, FakeAsk(answer))


@pytest.mark.parametrize("answer", ["", "no", "n", "sure", "yes please", "yy", "ja", None, 1])
def test_anything_else_refuses(answer):
    assert not confirm(SHELL, FakeAsk(answer))


@pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError(), OSError("mic"), RuntimeError()])
def test_ask_failing_refuses_without_crash(error):
    assert not confirm(SHELL, FakeAsk(error))


def test_question_names_action_and_every_argument_in_full():
    ask = FakeAsk("no")
    long = "https://example.com/" + "a" * 500 + ".pdf"
    confirm(ToolCall("download_file", {"url": long, "dest": 'De"sk\ntop'}), ask)
    (q,) = ask.questions
    assert q.startswith("download_file: ")
    assert f'url = "{long}"' in q
    assert r'dest = "De\"sk\ntop"' in q  # quote and newline visible, not hidden


def test_question_format_from_spec():
    ask = FakeAsk("no")
    confirm(SHELL, ask)
    assert 'run_shell: command = "rm -rf ~/x"' in ask.questions[0]


@pytest.mark.parametrize("name", ["close_app", "download_file", "run_shell"])
def test_every_destructive_call_asks_again(name):
    ask = FakeAsk("yes")
    call = ToolCall(name, {"name": "Safari"})
    assert confirm(call, ask) and confirm(call, ask) and confirm(call, ask)
    assert len(ask.questions) == 3


def test_env_vars_do_not_skip_the_question(monkeypatch):
    for var in ["ASSUME_YES", "YES", "CI", "ASSISTANT_YES", "ASSISTANT_NO_CONFIRM"]:
        monkeypatch.setenv(var, "1")
    monkeypatch.setenv("CI", "true")
    ask = FakeAsk("no")
    assert not confirm(SHELL, ask)
    assert len(ask.questions) == 1


@pytest.mark.parametrize("arguments", [None, "rm -rf ~", ["x"]])
def test_non_dict_arguments_refuse_without_crash(arguments):
    assert not confirm(ToolCall("run_shell", arguments), FakeAsk("yes"))
