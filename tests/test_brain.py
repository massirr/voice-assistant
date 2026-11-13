"""brain.decide with Ollama mocked: no model, no network (spec #7)."""

import io
import json
import urllib.error

import pytest

from assistant import brain
from assistant.brain import Answer, Error, Rejection, ToolCall


class FakeOllama:
    """Stands in for urllib.request.urlopen; replays queued replies and records every request body."""

    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []

    def __call__(self, req, timeout):
        self.requests.append((req.full_url, json.loads(req.data), timeout))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())


def http_error(code, text=""):
    return urllib.error.HTTPError("http://x/api/chat", code, "err", {}, io.BytesIO(text.encode()))


def call(tool, /, **arguments):
    return {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"function": {"name": tool, "arguments": arguments}}],
        }
    }


@pytest.fixture
def ollama(monkeypatch):
    def install(*replies):
        fake = FakeOllama(*replies)
        monkeypatch.setattr(brain.urllib.request, "urlopen", fake)
        return fake

    for var in ("ASSISTANT_OLLAMA_HOST", "ASSISTANT_MODEL", "ASSISTANT_TIMEOUT"):
        monkeypatch.delenv(var, raising=False)
    return install


# 1. command + every tool, without "destructive"
def test_sends_command_and_all_tools_without_destructive(ollama):
    fake = ollama(call("open_app", name="Safari"))
    brain.decide("open Safari")
    _, body, _ = fake.requests[0]
    assert body["messages"][-1] == {"role": "user", "content": "open Safari"}
    assert [t["function"]["name"] for t in body["tools"]] == list(brain.BY_NAME)
    assert all("destructive" not in t for t in body["tools"])


# 2. env vars with defaults, num_ctx explicit
def test_defaults(ollama):
    fake = ollama(call("open_app", name="Safari"))
    brain.decide("open Safari")
    url, body, timeout = fake.requests[0]
    assert url == "http://localhost:11434/api/chat"
    assert body["model"] == "qwen2.5:7b-instruct"
    assert body["options"]["num_ctx"] == brain.NUM_CTX
    assert timeout == 60


def test_env_overrides(ollama, monkeypatch):
    fake = ollama(call("open_app", name="Safari"))
    monkeypatch.setenv("ASSISTANT_OLLAMA_HOST", "http://box:1234/")
    monkeypatch.setenv("ASSISTANT_MODEL", "llama3.1:8b-instruct")
    monkeypatch.setenv("ASSISTANT_TIMEOUT", "5")
    brain.decide("open Safari")
    url, body, timeout = fake.requests[0]
    assert (url, body["model"], timeout) == ("http://box:1234/api/chat", "llama3.1:8b-instruct", 5)


# 3. three distinguishable results
def test_tool_call(ollama):
    ollama(call("web_search", query="weather in Geel"))
    assert brain.decide("search for the weather in Geel") == ToolCall(
        "web_search", {"query": "weather in Geel"}
    )


def test_optional_argument_may_be_omitted(ollama):
    ollama(call("download_file", url="https://example.com/a.pdf"))
    assert brain.decide("download it") == ToolCall(
        "download_file", {"url": "https://example.com/a.pdf"}
    )


def test_arguments_as_json_string(ollama):
    reply = call("open_app")
    reply["message"]["tool_calls"][0]["function"]["arguments"] = '{"name": "Safari"}'
    ollama(reply)
    assert brain.decide("open Safari") == ToolCall("open_app", {"name": "Safari"})


def test_plain_answer(ollama):
    ollama({"message": {"role": "assistant", "content": " 4 "}})
    assert brain.decide("what is 2 plus 2") == Answer("4")


def test_empty_answer_is_rejected(ollama):
    ollama({"message": {"role": "assistant", "content": ""}})
    assert isinstance(brain.decide("hmm"), Rejection)


# 4. validation
@pytest.mark.parametrize(
    "reply",
    [
        call("delete_everything", path="/"),  # unknown tool
        call("open_app"),  # missing required
        call("open_app", name="Safari", force="yes"),  # argument not in properties
        call("open_app", name=42),  # not a string
        call("open_app", name="  "),  # empty required
        call("download_file", url="https://x/a", dest=None),  # optional but not a string
    ],
)
def test_invalid_tool_calls_are_rejected(ollama, reply):
    ollama(reply)
    assert isinstance(brain.decide("x"), Rejection)


@pytest.mark.parametrize(
    "reply",
    [
        [1, 2],  # top level not an object
        {"message": {"tool_calls": ["open_app"]}},  # call not an object
        {"message": {"tool_calls": [{"function": "x"}]}},  # function not an object
    ],
)
def test_malformed_reply_rejected_not_crash(ollama, reply):
    ollama(reply)
    assert isinstance(brain.decide("x"), Rejection)


def test_bad_json_string_arguments_rejected(ollama):
    reply = call("open_app")
    reply["message"]["tool_calls"][0]["function"]["arguments"] = "{not json"
    ollama(reply)
    assert isinstance(brain.decide("x"), Rejection)


# 5. one action per command
def test_two_tool_calls_rejected(ollama):
    reply = call("open_app", name="Safari")
    reply["message"]["tool_calls"] *= 2
    ollama(reply)
    assert isinstance(brain.decide("open Safari twice"), Rejection)


# 6. errors, and the no-tool-support retry
@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.URLError(ConnectionRefusedError()),
        TimeoutError(),
        http_error(500),
        http_error(404, '{"error":"model not found"}'),
        http_error(400, '{"error":"something else"}'),
    ],
)
def test_ollama_failures_give_error(ollama, failure):
    ollama(failure)
    assert isinstance(brain.decide("open Safari"), Error)


def test_non_json_reply_gives_error(ollama, monkeypatch):
    monkeypatch.setattr(brain.urllib.request, "urlopen", lambda req, timeout: io.BytesIO(b"<html>"))
    assert isinstance(brain.decide("open Safari"), Error)


def test_bad_timeout_env_gives_error(ollama, monkeypatch):
    monkeypatch.setenv("ASSISTANT_TIMEOUT", "soon")
    assert isinstance(brain.decide("open Safari"), Error)


def test_no_tool_support_retries_once_without_tools(ollama):
    fake = ollama(
        http_error(400, '{"error":"registry.ollama.ai/library/x does not support tools"}'),
        {"message": {"role": "assistant", "content": "I can't use tools."}},
    )
    assert brain.decide("open Safari") == Answer("I can't use tools.")
    assert "tools" in fake.requests[0][1] and "tools" not in fake.requests[1][1]


def test_empty_retry_answer_rejected(ollama):
    ollama(http_error(400, "does not support tools"), {"message": {"content": ""}})
    assert isinstance(brain.decide("open Safari"), Rejection)


def test_retry_failure_gives_error(ollama):
    ollama(http_error(400, "does not support tools"), http_error(500))
    assert isinstance(brain.decide("open Safari"), Error)
