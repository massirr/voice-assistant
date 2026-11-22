"""Safety: a destructive tool call runs only after a clear yes. Fails closed."""

import json

from assistant.brain import TOOLS

# a tool without the "destructive" key is treated as destructive: fail closed
DESTRUCTIVE = {t["function"]["name"]: t.get("destructive", True) for t in TOOLS}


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
