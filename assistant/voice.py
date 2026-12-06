"""Ears (#11): record from the mic until silence, then transcribe locally with Whisper. Only imported with --voice.
Wake word (#12): wait until openWakeWord hears e.g. "hey Jarvis", then the normal recording starts."""

import os

import numpy as np

RATE = 16000  # Whisper wants 16 kHz mono
BLOCK = 0.1  # seconds per chunk read from the mic
SILENCE_END = 1.5  # this much quiet after speech ends the recording
NO_SPEECH = 5.0  # give up if nobody started talking by then
CAP = 15.0  # hard stop
CALIBRATE = 3  # first blocks (0.3 s) measure the room noise
LANGUAGES = ("en", "nl")
WAKE_FRAME = 1280  # 80 ms at 16 kHz: what openWakeWord expects
WAKE_THRESHOLD = 0.5  # openWakeWord's own default
WAKE_MUTE = 25  # frames (2 s) of pure zeros = mic access denied

_model = None
_wake = None


class VoiceError(Exception):
    """Mic or speech model can't be used: the loop falls back to typing."""


def record():
    """Record until ~1.5 s of silence after speech. Returns float32 audio in memory, or None if nobody spoke."""
    import sounddevice as sd  # here, not at the top: CI has no audio library

    n = int(RATE * BLOCK)
    chunks, noise, spoke, quiet = [], [], False, 0.0
    try:
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=n) as stream:
            for i in range(int(CAP / BLOCK)):
                block = stream.read(n)[0][:, 0]
                chunks.append(block)
                level = float(np.sqrt(np.mean(block**2)))
                if i < CALIBRATE:
                    noise.append(level)
                    continue
                # 3x the room noise counts as speech; clamped so a loud start or a dead-quiet room still works
                threshold = min(max(3 * float(np.median(noise)), 0.01), 0.05)
                if level > threshold:
                    spoke, quiet = True, 0.0
                else:
                    quiet += BLOCK
                if spoke and quiet >= SILENCE_END:
                    break
                if not spoke and (i + 1) * BLOCK >= NO_SPEECH:
                    break
    except (sd.PortAudioError, OSError) as e:
        raise VoiceError(f"microphone not available ({e})") from e
    audio = np.concatenate(chunks)
    if not np.any(audio):  # macOS gives pure zeros, not an error, when mic access is denied
        raise VoiceError(
            "the microphone only gives silence: allow it in System Settings → Privacy & Security → Microphone"
        )
    return audio if spoke else None


def load():
    """Load the Whisper model once (first run downloads it to the Hugging Face cache, outside the repo)."""
    global _model
    if _model is None:
        try:
            import sounddevice  # noqa: F401  checked here so a missing audio library falls back at startup
        except (ImportError, OSError) as e:
            raise VoiceError(f"audio library not available ({e})") from e
        from faster_whisper import WhisperModel

        name = os.environ.get("ASSISTANT_WHISPER_MODEL", "small")
        try:
            # CTranslate2 has no Apple GPU backend: CPU with int8 is the fast option on a Mac
            _model = WhisperModel(name, device="cpu", compute_type="int8")
        except Exception as e:
            raise VoiceError(f"Whisper model {name!r} failed to load ({e})") from e
    return _model


def transcribe(audio):
    """Audio -> text. Language is detected, but only English or Dutch can win."""
    model = load()
    try:
        _, _, probs = model.detect_language(audio)
        scores = dict(probs)
        language = max(LANGUAGES, key=lambda lang: scores.get(lang, 0.0))
        segments, _ = model.transcribe(audio, language=language, beam_size=5)
        return " ".join(s.text.strip() for s in segments).strip()
    except Exception as e:
        raise VoiceError(f"transcription failed ({e})") from e


def load_wake():
    """Load the wake word model once (first run downloads ~1 MB files into the openwakeword package, outside the repo).
    Returns the wake word's name."""
    global _wake
    word = os.environ.get("ASSISTANT_WAKE_WORD", "hey_jarvis")
    if _wake is None:
        try:
            import openwakeword
            from openwakeword.model import Model
            from openwakeword.utils import download_models

            if word not in openwakeword.MODELS:
                raise ValueError(
                    f"not a built-in model, pick one of {', '.join(openwakeword.MODELS)}"
                )
            download_models(model_names=[word])  # skips files that are already there
            _wake = Model(wakeword_models=[word], inference_framework="onnx")
        except Exception as e:
            raise VoiceError(f"wake word {word!r} not available ({e})") from e
    return word


def wait_for_wake():
    """Block until the wake word is heard. Frames only go to the wake model and are dropped: nothing is kept.
    The mic stream is closed before returning, so record() can open it again."""
    import sounddevice as sd

    _wake.reset()  # forget the end of the last command
    try:
        with sd.InputStream(
            samplerate=RATE, channels=1, dtype="int16", blocksize=WAKE_FRAME
        ) as stream:
            muted = 0
            while True:
                frame = stream.read(WAKE_FRAME)[0][:, 0]
                muted = 0 if frame.any() else muted + 1
                if muted >= WAKE_MUTE:
                    raise VoiceError(
                        "the microphone only gives silence: allow it in System Settings → Privacy & Security → Microphone"
                    )
                if max(_wake.predict(frame).values()) > WAKE_THRESHOLD:
                    return
    except (sd.PortAudioError, OSError) as e:
        raise VoiceError(f"microphone not available ({e})") from e
