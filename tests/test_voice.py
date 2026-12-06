"""Push-to-talk (#11) with mic and Whisper faked: no audio hardware, no model, nothing really runs."""

import sys
import types

import numpy as np
import pytest

import assistant
from assistant import __main__ as cli
from assistant import speak
from assistant.brain import ToolCall


class VoiceError(Exception):
    pass


@pytest.fixture
def ears(monkeypatch):
    """A fake assistant.voice: each record() pops an audio (or exception), each transcribe() pops a text.
    `say` is faked too (--voice turns speech on): fake.spoken lists what would be said."""
    fake = types.SimpleNamespace(
        VoiceError=VoiceError, recordings=[], texts=[], spoken=[], load=lambda: None
    )
    monkeypatch.setattr(speak, "check", lambda: True)
    monkeypatch.setattr(speak, "speak", lambda text, cut=True: fake.spoken.append(text) or True)

    def record():
        item = fake.recordings.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    fake.record = record
    fake.transcribe = lambda audio: fake.texts.pop(0)
    monkeypatch.setitem(sys.modules, "assistant.voice", fake)
    monkeypatch.setattr(assistant, "voice", fake, raising=False)
    return fake


SOUND = np.ones(10, dtype=np.float32)


def test_transcript_goes_through_handle_and_is_logged(chain, ears, capsys):
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    ears.recordings, ears.texts = [SOUND], ["open Calculator"]
    chain["keys"] = [""]
    cli.main(["--voice"])
    assert "Heard: open Calculator" in capsys.readouterr().out
    assert [c.name for c in chain["ran"]] == ["open_app"]
    assert chain["logged"]()[0]["transcript"] == "open Calculator"
    assert ears.spoken == ["did open_app"]  # #4 criterion 7: --voice implies --speak


@pytest.mark.parametrize("audio, text", [(None, None), (SOUND, "  ")])
def test_nothing_heard_never_reaches_brain(chain, ears, capsys, audio, text):
    ears.recordings, ears.texts = [audio], [text]
    chain["keys"] = [""]
    cli.main(["--voice"])  # the fake brain has no replies: calling it would raise KeyError
    assert cli.DIDNT_CATCH in capsys.readouterr().out
    assert chain["ran"] == []


QUIT = ToolCall("close_app", {"name": "Calculator"})


@pytest.mark.parametrize("answer", ["Yes.", "yes", "Ja!", " ja ", "Yeah"])
def test_spoken_yes_runs_the_destructive_call(chain, ears, answer):
    chain["replies"]["quit Calculator"] = QUIT
    ears.recordings, ears.texts = [SOUND, SOUND], ["quit Calculator", answer]
    chain["keys"] = [""]  # one Enter for the command, the answer is spoken
    cli.main(["--voice"])
    assert [c.name for c in chain["ran"]] == ["close_app"]
    assert chain["logged"]()[0]["confirmed"] is True
    assert ears.spoken[0].startswith("close_app") and ears.spoken[-1] == "did close_app"


@pytest.mark.parametrize(
    "answer",
    [
        "No.",
        "nee",
        "yes no",
        "Yes, please.",
        "yesterday",
        "Jazz",
        "  ",
        "Quit Calculator",
        "Y.",
        "y",
    ],
)
def test_anything_but_a_clear_spoken_yes_never_runs(chain, ears, answer):
    chain["replies"]["quit Calculator"] = QUIT
    ears.recordings, ears.texts = [SOUND, SOUND], ["quit Calculator", answer]
    chain["keys"] = [""]  # blank answer -> typed fallback -> end of input: still not a yes
    cli.main(["--voice"])
    assert chain["ran"] == []
    assert chain["logged"]()[0]["confirmed"] is False


def test_silent_answer_falls_back_to_typing_and_typed_no_never_runs(chain, ears, capsys):
    chain["replies"]["quit Calculator"] = QUIT
    ears.recordings, ears.texts = [SOUND, None], ["quit Calculator"]
    chain["keys"] = ["", "no"]
    cli.main(["--voice"])
    assert cli.DIDNT_CATCH in capsys.readouterr().out
    assert any(p.startswith("close_app") for p in chain["prompts"])  # asked again, typed
    assert chain["ran"] == []


@pytest.mark.parametrize("error", [KeyboardInterrupt(), RuntimeError("driver crash")])
def test_ctrl_c_or_crash_while_answering_never_runs(chain, ears, error):
    chain["replies"]["quit Calculator"] = QUIT
    ears.recordings, ears.texts = [SOUND, error], ["quit Calculator"]
    chain["keys"] = [""]  # nothing typed afterwards: end of input
    cli.main(["--voice"])
    assert chain["ran"] == []


def test_mic_error_while_answering_falls_back_to_typing(chain, ears, capsys):
    chain["replies"]["quit Calculator"] = QUIT
    ears.recordings, ears.texts = [SOUND, VoiceError("mic gone")], ["quit Calculator"]
    chain["keys"] = ["", "yes"]
    cli.main(["--voice"])
    assert "Voice off, typing only: mic gone" in capsys.readouterr().out
    assert [c.name for c in chain["ran"]] == ["close_app"]  # the typed yes still counts


def test_mic_error_falls_back_to_typing(chain, ears, capsys):
    chain["replies"]["open Calculator"] = ToolCall("open_app", {"name": "Calculator"})
    ears.recordings = [VoiceError("microphone not available")]
    chain["keys"] = ["", "open Calculator"]
    cli.main(["--voice"])
    assert "Voice off, typing only: microphone not available" in capsys.readouterr().out
    assert [c.name for c in chain["ran"]] == ["open_app"]


def test_model_load_failure_falls_back_to_typing(chain, ears, capsys):
    def broken():
        raise VoiceError("Whisper model 'small' failed to load")

    ears.load = broken
    cli.main(["--voice"])
    assert "Voice off, typing only: Whisper model" in capsys.readouterr().out


def test_typed_mode_never_imports_voice(chain, monkeypatch):
    monkeypatch.delitem(sys.modules, "assistant.voice", raising=False)
    monkeypatch.delattr(assistant, "voice", raising=False)
    cli.main([])
    assert "assistant.voice" not in sys.modules


# --- the real recorder and transcriber, with sounddevice and Whisper faked ---


def fake_mic(monkeypatch, levels):
    """Fake sounddevice: each 0.1 s block has the given constant level."""
    from assistant import voice

    blocks = iter(levels)

    class Stream:
        def __init__(self, **kw):
            self.reads = 0

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            self.reads += 1
            return np.full((n, 1), next(blocks, 0.001), dtype=np.float32), False

    sd = types.SimpleNamespace(
        InputStream=Stream, PortAudioError=type("PortAudioError", (Exception,), {})
    )
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    return voice


def test_record_stops_after_silence_following_speech(monkeypatch):
    voice = fake_mic(monkeypatch, [0.001] * 3 + [0.3] * 10 + [0.001] * 100)
    audio = voice.record()
    # 0.3 s calibration + 1 s speech + 1.5 s silence
    assert audio is not None and len(audio) == pytest.approx(2.8 * voice.RATE, rel=0.05)


def test_record_gives_up_without_speech(monkeypatch):
    voice = fake_mic(monkeypatch, [])
    assert voice.record() is None


def test_record_hard_cap(monkeypatch):
    voice = fake_mic(monkeypatch, [0.001] * 3 + [0.3] * 1000)
    assert len(voice.record()) == pytest.approx(voice.CAP * voice.RATE)


def test_missing_audio_library_fails_at_load_not_mid_loop(monkeypatch):
    from assistant import voice

    monkeypatch.setitem(sys.modules, "sounddevice", None)  # makes `import sounddevice` raise
    with pytest.raises(voice.VoiceError, match="audio library"):
        voice.load()


def test_denied_mic_gives_zeros_and_a_clear_error(monkeypatch):
    voice = fake_mic(monkeypatch, [0.0] * 1000)
    with pytest.raises(voice.VoiceError, match="Privacy & Security"):
        voice.record()


@pytest.mark.parametrize(
    "probs, expected",
    [
        ([("af", 0.6), ("nl", 0.3), ("en", 0.1)], "nl"),
        ([("de", 0.5), ("en", 0.4), ("nl", 0.1)], "en"),
    ],
)
def test_only_english_or_dutch_can_win(monkeypatch, probs, expected):
    from assistant import voice

    used = {}

    class Model:
        def detect_language(self, audio):
            return probs[0][0], probs[0][1], probs

        def transcribe(self, audio, language, beam_size):
            used["language"] = language
            return [
                types.SimpleNamespace(text=" open "),
                types.SimpleNamespace(text="Safari "),
            ], None

    monkeypatch.setattr(voice, "_model", Model())
    assert voice.transcribe(SOUND) == "open Safari"
    assert used["language"] == expected
