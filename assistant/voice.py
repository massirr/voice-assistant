"""Ears (#11): record from the mic until silence, then transcribe locally with Whisper. Only imported with --voice."""

import os

import numpy as np

RATE = 16000  # Whisper wants 16 kHz mono
BLOCK = 0.1  # seconds per chunk read from the mic
SILENCE_END = 1.5  # this much quiet after speech ends the recording
NO_SPEECH = 5.0  # give up if nobody started talking by then
CAP = 15.0  # hard stop
CALIBRATE = 3  # first blocks (0.3 s) measure the room noise
LANGUAGES = ("en", "nl")

_model = None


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
