"""Wake word (#12) with openWakeWord, mic and Whisper faked: no audio hardware, no model, nothing really runs."""

import sys
import types

import numpy as np
import pytest

from assistant import __main__ as cli
from assistant.brain import ToolCall

SOUND = np.ones(10, dtype=np.float32)


def test_wake_word_starts_recording_and_command_runs(chain, ears, capsys):
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    ears.wakes, ears.recordings, ears.texts = [None], [SOUND], ["open Calculator"]
    cli.main(["--wake"])  # no wakes left afterwards = Ctrl-C
    out = capsys.readouterr().out
    assert 'Say "hey jarvis"' in out and "Listening…" in out
    assert [c.name for c in chain["ran"]] == ["open_app"]
    assert ears.spoken == ["did open_app"]  # --wake implies --voice implies --speak
    assert chain["prompts"] == []  # nothing typed: no "> " prompt in wake mode


def test_destructive_plus_spoken_no_never_runs_then_waits_again(chain, ears):
    chain["replies"]["quit Calculator"] = ToolCall("close_app", {"name": "Calculator"})
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    ears.wakes = [None, None]
    ears.recordings = [SOUND, SOUND, SOUND]
    ears.texts = ["quit Calculator", "no", "open Calculator"]
    events, wait, record = [], ears.wait_for_wake, ears.record
    ears.wait_for_wake = lambda: events.append("wake") or wait()
    ears.record = lambda: events.append("record") or record()
    cli.main(["--wake"])
    assert [c.name for c in chain["ran"]] == ["open_app"]  # back to waiting after the "no"
    # criterion 6: no wake listening between the command and its spoken answer
    assert events == ["wake", "record", "record", "wake", "record", "wake"]
    assert chain["logged"]()[0]["confirmed"] is False


def test_wake_load_failure_falls_back_to_push_to_talk(chain, ears, capsys):
    def broken():
        raise ears.VoiceError("wake word 'nonsense' not available")

    ears.load_wake = broken
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    ears.recordings, ears.texts = [SOUND], ["open Calculator"]
    chain["keys"] = [""]  # Enter = talk, as in #11
    cli.main(["--wake"])
    assert "Wake word off, press Enter to talk: wake word 'nonsense'" in capsys.readouterr().out
    assert [c.name for c in chain["ran"]] == ["open_app"]


def test_mic_error_while_waiting_falls_back_to_push_to_talk(chain, ears, capsys):
    ears.wakes = [ears.VoiceError("microphone not available")]
    chain["keys"] = ["quit"]
    cli.main(["--wake"])
    assert "Wake word off, press Enter to talk: microphone not available" in capsys.readouterr().out
    assert chain["prompts"] == ["> "]


def test_ctrl_c_while_waiting_ends_cleanly(chain, ears):
    cli.main(["--wake"])  # first wait_for_wake raises KeyboardInterrupt: no traceback
    assert chain["ran"] == []


# --- the real wait_for_wake, with sounddevice and the wake model faked ---


def fake_wake(monkeypatch, frames, scores):
    """Fake sounddevice (int16 frames) and wake model (one score per frame). Returns voice and the frames read."""
    from assistant import voice

    frames, scores, read = iter(frames), iter(scores), []

    class Stream:
        open = False

        def __init__(self, **kw):
            pass

        def __enter__(self):
            Stream.open = True
            return self

        def __exit__(self, *a):
            Stream.open = False
            return False

        def read(self, n):
            frame = np.full((n, 1), next(frames), dtype=np.int16)
            read.append(frame)
            return frame, False

    class Model:
        def reset(self):
            pass

        def predict(self, frame):
            return {"hey_jarvis": next(scores)}

    sd = types.SimpleNamespace(
        InputStream=Stream, PortAudioError=type("PortAudioError", (Exception,), {})
    )
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    monkeypatch.setattr(voice, "_wake", Model())
    return voice, read, Stream


def test_wait_returns_on_wake_and_releases_the_mic(monkeypatch):
    voice, read, stream = fake_wake(monkeypatch, [5] * 10, [0.0, 0.1, 0.3, 0.9, 0.0])
    voice.wait_for_wake()
    assert len(read) == 4  # stops at the first score above 0.5
    assert stream.open is False  # closed before record() opens the mic again


def test_denied_mic_while_waiting_gives_a_clear_error(monkeypatch):
    voice, _, _ = fake_wake(monkeypatch, [0] * 100, [0.0] * 100)
    with pytest.raises(voice.VoiceError, match="Privacy & Security"):
        voice.wait_for_wake()


def test_unknown_wake_word_is_a_clear_error(monkeypatch):
    from assistant import voice

    # a fake openwakeword, so the name check is what fails (CI has no openwakeword at all)
    fake = types.SimpleNamespace(MODELS={"hey_jarvis": {}, "alexa": {}})
    monkeypatch.setitem(sys.modules, "openwakeword", fake)
    monkeypatch.setitem(sys.modules, "openwakeword.model", types.SimpleNamespace(Model=None))
    monkeypatch.setitem(
        sys.modules, "openwakeword.utils", types.SimpleNamespace(download_models=None)
    )
    monkeypatch.setattr(voice, "_wake", None)
    monkeypatch.setenv("ASSISTANT_WAKE_WORD", "nonsense")
    with pytest.raises(
        voice.VoiceError,
        match="wake word 'nonsense' not available \\(not a built-in model, pick one of hey_jarvis, alexa",
    ):
        voice.load_wake()
