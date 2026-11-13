"""Brain: one typed command -> one checked tool call, a plain answer, a rejection or an error. Never executes."""

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

TOOLS = json.loads((Path(__file__).parent / "tools.json").read_text())
BY_NAME = {t["function"]["name"]: t["function"] for t in TOOLS}
# Ollama gets plain tool format: the safety-only "destructive" key is stripped.
OLLAMA_TOOLS = [{k: v for k, v in t.items() if k != "destructive"} for t in TOOLS]
NUM_CTX = 4096  # set explicitly: Ollama's default can silently truncate the tool list


@dataclass
class ToolCall:
    name: str
    arguments: dict


@dataclass
class Answer:
    text: str


@dataclass
class Rejection:
    """The model answered, but not with something we may pass on."""

    reason: str


@dataclass
class Error:
    """Ollama could not be reached or failed; nothing was decided."""

    reason: str


def decide(command: str):
    """Return ToolCall, Answer, Rejection or Error for one typed command."""
    # ASSISTANT_* prefix, not OLLAMA_HOST: that one is often set to "0.0.0.0:11434" (no scheme) for the server.
    host = os.environ.get("ASSISTANT_OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    model = os.environ.get("ASSISTANT_MODEL", "qwen2.5:7b-instruct")
    try:
        timeout = float(os.environ.get("ASSISTANT_TIMEOUT", "60"))
    except ValueError:
        return Error("ASSISTANT_TIMEOUT is not a number")
    body = {
        "model": model,
        "messages": [{"role": "user", "content": command}],
        "tools": OLLAMA_TOOLS,
        "stream": False,
        "options": {"num_ctx": NUM_CTX},
    }
    try:
        try:
            reply = _post(f"{host}/api/chat", body, timeout)
        except urllib.error.HTTPError as e:
            if e.code != 400 or "does not support tools" not in e.read().decode(errors="replace"):
                raise
            del body["tools"]  # model without tool support: one retry, plain answer only
            reply = _post(f"{host}/api/chat", body, timeout)
    except urllib.error.HTTPError as e:
        return Error(f"Ollama answered HTTP {e.code} (is model '{model}' pulled?)")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return Error(f"Ollama not reachable at {host}: {getattr(e, 'reason', e)}")
    except ValueError:
        return Error("Ollama sent a reply that is not JSON")
    try:
        return _check(reply.get("message", {}))
    except (
        AttributeError,
        TypeError,
    ):  # valid JSON but not Ollama's shape (non-dict reply, call or function)
        return Rejection("malformed reply from Ollama")


def _post(url, body, timeout):
    req = urllib.request.Request(
        url, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _check(message):
    calls = message.get("tool_calls") or []
    if len(calls) > 1:
        return Rejection(f"{len(calls)} tool calls in one answer; v1 allows one action per command")
    if not calls:
        text = (message.get("content") or "").strip()
        return Answer(text) if text else Rejection("empty answer")
    fn = calls[0].get("function", {})
    name, args = fn.get("name"), fn.get("arguments", {})
    if name not in BY_NAME:
        return Rejection(f"unknown tool {name!r}")
    if isinstance(args, str):  # some models send arguments as a JSON string
        try:
            args = json.loads(args)
        except ValueError:
            return Rejection(f"{name}: arguments are not valid JSON")
    if not isinstance(args, dict):
        return Rejection(f"{name}: arguments are not an object")
    params = BY_NAME[name]["parameters"]
    for key, value in args.items():
        if key not in params["properties"]:
            return Rejection(f"{name}: unknown argument {key!r}")
        if not isinstance(value, str):
            return Rejection(f"{name}: argument {key!r} is not a string")
    for key in params.get("required", []):
        if not args.get(key, "").strip():
            return Rejection(f"{name}: required argument {key!r} is missing or empty")
    return ToolCall(name, args)
