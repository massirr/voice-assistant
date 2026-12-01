"""Demo 1: type a command, the whole chain runs (brain -> confirm -> executor -> log), the result is printed."""

from assistant.brain import Answer, ToolCall, decide
from assistant.executors.mac import run
from assistant.safety import DESTRUCTIVE, confirm, log_action

NOT_RUN = "Not run."


def handle(line):
    """Handle one typed command. The only path from brain to executor, and it goes through confirm."""
    result = decide(line)
    if isinstance(result, Answer):
        print(result.text)
        return
    if not isinstance(result, ToolCall):  # Rejection or Error: nothing runs
        print(f"Sorry, nothing ran: {result.reason}")
        return
    approved = confirm(result, input)
    # None = safe tool, no question asked (see safety.log_action)
    asked = approved if DESTRUCTIVE.get(result.name, True) else None
    if approved:
        _, text = run(result)
    else:
        text = NOT_RUN
    print(text)
    log_action(line, result.name, result.arguments, asked, text)


def main():
    print("Type a command (quit, exit or Ctrl-D to stop).")
    try:
        while True:
            line = input("> ").strip()
            if line.lower() in ("quit", "exit"):
                break
            if line:
                handle(line)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
