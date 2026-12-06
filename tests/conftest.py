"""Shared fakes: the whole chain without a model, without running anything on the Mac."""

import json
import sys
import types

import pytest

import assistant
from assistant import __main__ as cli
from assistant import safety, speak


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


class VoiceError(Exception):
    pass


@pytest.fixture
def ears(monkeypatch):
    """A fake assistant.voice: each record() pops an audio (or exception), each transcribe() pops a text,
    each wait_for_wake() pops None (= heard) or an exception; no wakes left = Ctrl-C.
    `say` is faked too (--voice turns speech on): fake.spoken lists what would be said."""
    fake = types.SimpleNamespace(
        VoiceError=VoiceError,
        recordings=[],
        texts=[],
        wakes=[],
        spoken=[],
        load=lambda: None,
        load_wake=lambda: "hey_jarvis",
    )
    monkeypatch.setattr(speak, "check", lambda: True)
    monkeypatch.setattr(speak, "speak", lambda text, cut=True: fake.spoken.append(text) or True)

    def record():
        item = fake.recordings.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    def wait_for_wake():
        item = fake.wakes.pop(0) if fake.wakes else KeyboardInterrupt()
        if item is not None:
            raise item

    fake.record = record
    fake.wait_for_wake = wait_for_wake
    fake.transcribe = lambda audio: fake.texts.pop(0)
    monkeypatch.setitem(sys.modules, "assistant.voice", fake)
    monkeypatch.setattr(assistant, "voice", fake, raising=False)
    return fake
