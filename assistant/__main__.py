"""Type a command; the whole chain runs (brain -> confirm -> executor -> log). With --speak, results are read aloud."""

import argparse

from assistant import speak
from assistant.brain import Answer, ToolCall, decide
from assistant.executors.mac import run
from assistant.safety import DESTRUCTIVE, confirm, log_action

NOT_RUN = "Not run."
speaking = False  # set by --speak; off after the first speech failure


def tell(text):
    """Every message for the user goes through here: printed, and spoken with --speak."""
    global speaking
    print(text)
    if speaking:
        speaking = speak.speak(text)


def ask(question):
    """The confirm question: spoken first (with --speak), the answer is always typed."""
    global speaking
    if speaking:
        speaking = speak.speak(question, cut=False)  # what you approve must be heard in full
    return input(question)


def handle(line):
    """Handle one typed command. The only path from brain to executor, and it goes through confirm."""
    result = decide(line)
    if isinstance(result, Answer):
        tell(result.text)
        return
    if not isinstance(result, ToolCall):  # Rejection or Error: nothing runs
        tell(f"Sorry, nothing ran: {result.reason}")
        return
    approved = confirm(result, ask)
    # None = safe tool, no question asked (see safety.log_action)
    asked = approved if DESTRUCTIVE.get(result.name, True) else None
    if approved:
        _, text = run(result)
    else:
        text = NOT_RUN
    tell(text)
    log_action(line, result.name, result.arguments, asked, text)


def main(argv=None):
    global speaking
    parser = argparse.ArgumentParser(prog="python -m assistant")
    parser.add_argument("--speak", action="store_true", help="read every result aloud (macOS say)")
    speaking = parser.parse_args(argv).speak and speak.check()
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
