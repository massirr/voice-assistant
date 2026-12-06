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
# a spoken answer approves only if it is exactly one of these; Whisper often writes a lone "ja" as "Yeah"
YES = ("yes", "ja", "yeah")
speaking = False  # set by --speak; off after the first speech failure
ears = None  # the voice module while --voice is on; None = typing only


def tell(text):
    """Every message for the user goes through here: printed, and spoken with --speak."""
    global speaking
    print(text)
    if speaking:
        speaking = speak.speak(text)


def ask(question):
    """The confirm question: spoken first (with --speak). With --voice the answer is spoken, else typed.
    Only a clear "yes"/"ja" approves; silence or a mic error falls back to typing, never to yes."""
    global speaking
    if speaking:
        speaking = speak.speak(question, cut=False)  # what you approve must be heard in full
    if ears:
        print(question)
        heard = _hear_or_off()
        if heard:
            word = heard.strip().strip(".,!?").lower()  # Whisper writes "Yes." or "Ja!"
            return "yes" if word in YES else "no"  # never pass "y" etc. on to confirm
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


def _hear_or_off(timing=False):
    """hear() with the mic; any mic/model error switches voice off and gives "" (the caller falls back to typing)."""
    global ears
    try:
        return hear(ears, timing)
    except Exception as e:
        print(f"Voice off, typing only: {e}")
        ears = None
        return ""


def main(argv=None):
    global speaking, ears
    parser = argparse.ArgumentParser(prog="python -m assistant")
    parser.add_argument("--voice", action="store_true", help="empty Enter = speak a command")
    parser.add_argument("--speak", action="store_true", help="read every result aloud (macOS say)")
    parser.add_argument(
        "--wake", action="store_true", help='say "hey Jarvis" instead of pressing Enter'
    )
    parser.add_argument(
        "--timing", action="store_true", help="with --voice: print transcription time"
    )
    args = parser.parse_args(argv)
    args.voice = args.voice or args.wake  # #12 criterion 8: --wake implies --voice (and so --speak)
    # #4 criterion 7: --voice implies --speak
    speaking = (args.speak or args.voice) and speak.check()

    ears = None
    if args.voice:
        try:
            from assistant import voice  # Whisper is only imported and loaded in voice mode

            voice.load()
            ears = voice
        except Exception as e:
            print(f"Voice off, typing only: {e}")
    waking = False
    if args.wake and ears:
        try:
            word = ears.load_wake()
            waking = True
        except Exception as e:
            print(f"Wake word off, press Enter to talk: {e}")
    if waking:
        print(f'Say "{word.replace("_", " ")}", then your command (Ctrl-C to stop).')
    else:
        print(
            "Press Enter and speak, or type a command (quit, exit or Ctrl-D to stop)."
            if ears
            else "Type a command (quit, exit or Ctrl-D to stop)."
        )
    try:
        while True:
            if waking and ears:
                try:
                    ears.wait_for_wake()  # mic closed again before hear() opens it
                except Exception as e:
                    print(f"Wake word off, press Enter to talk: {e}")
                    waking = False
                    continue
                line = _hear_or_off(args.timing)
            else:
                line = input("> ").strip()
                if line.lower() in ("quit", "exit"):
                    break
                if not line and ears:
                    line = _hear_or_off(args.timing)
            if line:
                handle(line)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
