"""Mouth (#4): read a message aloud with macOS `say`. Never raises: a failure is one warning and speech goes off."""

import os
import re
import subprocess
import sys

LIMIT = 200  # characters spoken; the full text is always printed
MORE = "see the screen for the rest"


def check():
    """True if speech can work. `say -v Unknown` silently uses the default voice, so the voice is checked here."""
    voice = os.environ.get("ASSISTANT_VOICE")
    try:
        listing = subprocess.run(
            ["say", "-v", "?"], capture_output=True, text=True, check=True
        ).stdout
    except (OSError, subprocess.SubprocessError) as e:
        return _warn(f"`say` not available ({e})")
    # each line: "<name, may contain spaces>   <locale like nl_NL>   # sample"
    names = {m.group(1) for m in re.finditer(r"^(.+?)\s+[a-z]{2,3}_[A-Za-z0-9]+\s", listing, re.M)}
    if voice and voice not in names:
        return _warn(f"voice {voice!r} is not installed (`say -v '?'` lists them)")
    return True


def speak(text, cut=True):
    """Say `text`, cut at ~200 characters unless cut=False. Returns False if speech failed."""
    if cut and len(text) > LIMIT:
        text = f"{text[:LIMIT]}... {MORE}"
    voice = os.environ.get("ASSISTANT_VOICE")
    # list arguments and "--": model output can never become a shell command or a `say` option
    cmd = ["say", *(["-v", voice] if voice else []), "--", text]
    try:
        subprocess.run(cmd, capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return _warn(f"`say` failed ({e})")
    return True


def _warn(reason):
    print(f"warning: speech off, {reason}", file=sys.stderr)
    return False
