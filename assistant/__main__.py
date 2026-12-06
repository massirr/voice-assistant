"""Type (or with --voice, speak) a command; the whole chain runs (brain -> confirm -> executor -> log).
With --speak (or --voice), results are read aloud."""

import argparse
import time

from assistant import speak
from assistant.brain import Answer, ToolCall, decide
from assistant.executors.mac import run
from assistant.safety import DESTRUCTIVE, confirm, log_action

NOT_RUN = "Not run."
DIDNT_CATCH = "Didn't catch that."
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


def hear(voice, timing):
    """Record + transcribe one command. Returns the text ("" if nothing usable). VoiceError goes to the caller."""
    print("Listening…")
    audio = voice.record()
    if audio is None:
        tell(DIDNT_CATCH)
        return ""
    start = time.monotonic()
    text = voice.transcribe(audio)
    if timing:
        print(f"(transcribed in {time.monotonic() - start:.1f} s)")
    if not text.strip():
        tell(DIDNT_CATCH)
        return ""
    print(f"Heard: {text}")
    return text


def main(argv=None):
    global speaking
    parser = argparse.ArgumentParser(prog="python -m assistant")
    parser.add_argument("--voice", action="store_true", help="empty Enter = speak a command")
    parser.add_argument("--speak", action="store_true", help="read every result aloud (macOS say)")
    parser.add_argument(
        "--timing", action="store_true", help="with --voice: print transcription time"
    )
    args = parser.parse_args(argv)
    # #4 criterion 7: --voice implies --speak
    speaking = (args.speak or args.voice) and speak.check()

    voice = None
    if args.voice:
        try:
            from assistant import voice  # Whisper is only imported and loaded in voice mode

            voice.load()
        except Exception as e:
            print(f"Voice off, typing only: {e}")
            voice = None
    print(
        "Press Enter and speak, or type a command (quit, exit or Ctrl-D to stop)."
        if voice
        else "Type a command (quit, exit or Ctrl-D to stop)."
    )
    try:
        while True:
            line = input("> ").strip()
            if line.lower() in ("quit", "exit"):
                break
            if not line and voice:
                try:
                    line = hear(voice, args.timing)
                except voice.VoiceError as e:
                    print(f"Voice off, typing only: {e}")
                    voice = None
                    continue
            if line:
                handle(line)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
