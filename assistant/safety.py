"""Safety: an append-only log of every tool call, run or not."""

import json
import sys
from datetime import datetime
from pathlib import Path

LOG = Path(__file__).parent.parent / "logs" / "actions.jsonl"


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
