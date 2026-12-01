"""Safety: destructive tool confirmation and append-only action logging."""

import json
import sys
from datetime import datetime
from pathlib import Path

from assistant.brain import TOOLS

# a tool without the "destructive" key is treated as destructive: fail closed
DESTRUCTIVE = {t["function"]["name"]: t.get("destructive", True) for t in TOOLS}

LOG = Path(__file__).parent.parent / "logs" / "actions.jsonl"


def confirm(call, ask) -> bool:
    """True if `call` may run. Destructive tools ask every time; only 'yes'/'y' approves."""
    if call.name not in DESTRUCTIVE:
        return False
    if not DESTRUCTIVE[call.name]:
        return True
    try:
        # json.dumps shows every argument in full, quotes and newlines visible: what you approve is what runs
        args = ", ".join(
            f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in call.arguments.items()
        )
        answer = ask(f"{call.name}: {args}? yes/no ")
    # bad arguments, Ctrl-C, end of input, mic failure: not a yes
    except (Exception, KeyboardInterrupt):
        return False
    return isinstance(answer, str) and answer.strip().lower() in ("yes", "y")


def log_action(transcript, tool, args, confirmed, result):
    """Append one JSON line to logs/actions.jsonl. A failed write warns, never crashes."""
    line = {
        "time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "transcript": transcript,
        "tool": tool,
        "args": args,
        "confirmed": confirmed,  # None: safe tool, no question asked
        "result": result,
    }
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False, default=str) + "\n")
    except OSError as e:
        print(f"warning: action not logged ({e})", file=sys.stderr)
