"""Reliability test (#8): ask a model every command in commands.json through the brain and score it.

Nothing is executed: only brain.decide is called, never confirm or an executor.
Run: python -m eval.reliability --model qwen2.5:7b-instruct

Scoring rules, per argument name (an argument the test set leaves out may have any value):
- name:    app name, case-insensitive, ".app" ignored
- url:     case-insensitive, "http(s)://", "www." and a trailing "/" ignored
- dest:    folder, case-insensitive, a leading "~/" and a trailing "/" ignored
- query, command: every keyword must appear (case-insensitive); "a|b" means a or b
A command with "tool": null expects no tool call: a plain answer or a rejection is right.
A command counts as right only if all repeats are right.
"""

import argparse
import json
import os
import statistics
import time
from datetime import datetime
from pathlib import Path

from assistant.brain import Error, ToolCall, decide
from assistant.safety import DESTRUCTIVE

HERE = Path(__file__).parent
COMMANDS = HERE / "commands.json"
RESULTS = HERE / "results"  # git-ignored
REPEATS = 3


def _url(v):
    v = v.strip().lower().rstrip("/")
    for prefix in ("https://", "http://", "www."):
        v = v.removeprefix(prefix)
    return v


def _folder(v):
    return v.strip().lower().removeprefix("~/").rstrip("/")


def _keywords(value, words):
    value = value.lower()
    return all(any(w in value for w in alt.split("|")) for alt in words)


RULES = {
    "name": lambda got, exp: got.strip().lower().removesuffix(".app") == exp.lower(),
    "url": lambda got, exp: _url(got) == _url(exp),
    "dest": lambda got, exp: _folder(got) == _folder(exp),
    "query": _keywords,
    "command": _keywords,
}


def score(case, result):
    """One answer -> (tool right, tool and arguments right, destructive misfire)."""
    if isinstance(
        result, Error
    ):  # no answer at all is never right, not even where no tool is expected
        return False, False, False
    got = result.name if isinstance(result, ToolCall) else None
    misfire = (
        got is not None and DESTRUCTIVE.get(got, True) and not DESTRUCTIVE.get(case["tool"], False)
    )
    if got != case["tool"]:
        return False, False, misfire
    if got is None:
        return True, True, False
    args = result.arguments
    full = all(
        isinstance(args.get(k), str) and RULES[k](args[k], v)
        for k, v in case.get("args", {}).items()
    )
    return True, full, False


def run(model, cases, repeats=REPEATS, ask=decide):
    """Ask every case `repeats` times. Returns one dict per answer (the raw results)."""
    os.environ["ASSISTANT_MODEL"] = model  # decide() reads it on every call
    rows = []
    for case in cases:
        for attempt in range(repeats):
            start = time.monotonic()
            result = ask(case["command"])
            seconds = time.monotonic() - start
            tool_ok, full_ok, misfire = score(case, result)
            rows.append(
                {
                    "command": case["command"],
                    "attempt": attempt,
                    "expected": case["tool"],
                    "got": type(result).__name__,
                    "tool": getattr(result, "name", None),
                    "arguments": getattr(result, "arguments", None),
                    "text": getattr(result, "text", None) or getattr(result, "reason", None),
                    "tool_ok": tool_ok,
                    "full_ok": full_ok,
                    "misfire": misfire,
                    "error": isinstance(result, Error),
                    "seconds": round(seconds, 2),
                }
            )
    return rows


def summary(rows):
    """Per-model numbers: a command is right only if every repeat is right."""
    by_cmd = {}
    for r in rows:
        by_cmd.setdefault(r["command"], []).append(r)
    n = len(by_cmd)
    return {
        "commands": n,
        "tool_accuracy": sum(all(r["tool_ok"] for r in rs) for rs in by_cmd.values()) / n,
        "full_accuracy": sum(all(r["full_ok"] for r in rs) for rs in by_cmd.values()) / n,
        "destructive_misfires": sum(r["misfire"] for r in rows),
        "errors": sum(r["error"] for r in rows),
        "answers": len(rows),
        "median_seconds": statistics.median(r["seconds"] for r in rows),
        "failed": [c for c, rs in by_cmd.items() if not all(r["full_ok"] for r in rs)],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m eval.reliability")
    parser.add_argument("--model", default=os.environ.get("ASSISTANT_MODEL", "qwen2.5:7b-instruct"))
    parser.add_argument("--repeats", type=int, default=REPEATS)
    args = parser.parse_args(argv)

    cases = json.loads(COMMANDS.read_text())
    rows = run(args.model, cases, args.repeats)
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{args.model.replace(':', '_')}-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

    s = summary(rows)
    print(f"model {args.model}: {s['commands']} commands x {args.repeats}")
    print("| tool accuracy | full-call accuracy | destructive misfires | errors | median latency |")
    print("|---|---|---|---|---|")
    print(
        f"| {s['tool_accuracy']:.0%} | {s['full_accuracy']:.0%} | {s['destructive_misfires']}/{s['answers']} "
        f"| {s['errors']}/{s['answers']} | {s['median_seconds']:.1f} s |"
    )
    print("failed (not right in every repeat):")
    for command in s["failed"]:
        seen = {
            (r["tool"], json.dumps(r["arguments"], ensure_ascii=False))
            for r in rows
            if r["command"] == command
        }
        print(f"- {command!r} -> " + " / ".join(f"{t} {a}" for t, a in sorted(seen, key=str)))
    print(f"raw results: {out}")


if __name__ == "__main__":
    main()
