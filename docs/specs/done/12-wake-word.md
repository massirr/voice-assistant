# Wake word with openWakeWord  (#12)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: voice · Tests: `tests/test_wake.py`

## Goal
`python -m assistant --wake`: the assistant listens all the time for one wake word; when it hears it, it starts the
same recording as push-to-talk (#11) and the command goes through the normal chain.
As a user, I want to say the wake word instead of pressing a key, so that the assistant works hands-free.

## In plain words
This is the "doorbell". A tiny local model (openWakeWord) listens to the mic and only recognises one phrase. Nothing
is recorded or sent anywhere until it hears that phrase; then the normal recording (#11) starts. Pipeline: mic →
**wake word** → speech-to-text → brain → confirm → executor → speak. New term, **wake word**: a fixed phrase
("hey Jarvis") that switches the assistant from "waiting" to "listening to a command".

## Acceptance criteria
1. [x] `--wake` listens continuously with openWakeWord (local). On the wake word: a short signal ("Listening…"),
       then the #11 recording → transcript → `handle()`. Afterwards it goes back to waiting.
2. [x] Built-in model, default `hey_jarvis`, changeable via env var `ASSISTANT_WAKE_WORD` (`alexa`, `hey_mycroft`
       are the other built-ins). No custom model file in this issue; model files are never committed (rule 4).
3. [x] No account, no key: openWakeWord is open source (Apache 2.0) and needs no secret. *(Was: Picovoice access
       key. Picovoice's console is for companies only, so we can't get a key; see Notes.)*
4. [x] openWakeWord missing / model fails to load / mic fails → one clear message, fall back to Enter push-to-talk
       (#11).
5. [x] While waiting, audio frames are only passed to the wake model and dropped: nothing is stored or logged.
6. [x] While a destructive call waits for its confirmation, the wake word is not listened for; the confirmation
       still can't be skipped.
7. [x] Mic is released cleanly between wake listening and recording (no "device busy"); Ctrl-C ends without traceback.
8. [x] `--wake` implies `--voice` (and so `--speak`).
9. [x] Tests with the wake model and the recorder faked: wake detected → recording → `handle()`; load failure →
       fallback message; destructive + "no" → executor not called.

## Affected code
- `assistant/voice.py`: `load_wake()` and `wait_for_wake()` next to the #11 recorder (same `sounddevice`)
- `assistant/__main__.py`: `--wake` flag
- `requirements.txt`: `openwakeword`, macOS only (on Linux it needs `tflite-runtime`, which has no Python 3.12
  build, so CI would fail; tests fake it anyway)
- Contract change: none
- Safety: destructive tools still confirmed (criteria 6, 9); no secret any more (criterion 3)

## Out of scope
- A custom wake word ("Hey assistant"), Windows, running on Koze's Mac (voice is Ubald's Mac only).

## Reviews
- Reviewer (Behaviour): all 9 criteria met, nothing out of scope built. Fixed after review: the unknown-word test
  now fails on the name check (fake openwakeword), not on the missing package on CI.
- Reviewer (Safety): confirmation can't be skipped in wake mode, no audio or models stored, no key. Criterion 6 is
  now pinned by a test (no wake listening between a command and its spoken answer).
- Reviewer (Contract): `tools.json` unchanged; the macOS-only marker in `requirements.txt` is right for CI.

## Notes
- Decisions (Koze, 2026-12-02): built-in keyword so no training is needed.
- Changed by Ubald (2026-12-06): Porcupine → openWakeWord, because Picovoice only gives access keys to companies.
  `hey_jarvis` replaces `jarvis`. Trade-off for the paper: openWakeWord may be less accurate than Porcupine in noise.
- First check (2026-12-06, Mac voice via `say`): "hey jarvis" scores 0.999, "open calculator" and silence 0.000
  (threshold 0.5). Played through the speakers into the mic: 0.87 and 0.93.
- Depends on #11 (and its voice confirmation): this branch has #11 merged in; the PR waits for #11.
- First run downloads the model (~1 MB each) into the `openwakeword` package folder, outside the repo.
- Real mic, Mac voice played through the speakers (quiet path): woke 1 of 2 times; other phrases ("hey travis",
  "hello there", "open calculator") didn't wake it. Threshold stays 0.5 (openWakeWord's default); if Ubald's own
  voice misses often, make it an env var. Accuracy trade-off for the paper.
- `--wake` has no typed `quit`: Ctrl-C ends it (as printed).
- Tests: `tests/test_wake.py` (wake model, mic, Whisper, `say` faked); the `ears` fake moved to `tests/conftest.py`.
- Manual check: wake listener tested on the real mic (above). **The run with Ubald's own voice is still to do
  before merge.**

## Manual check (Ubald's Mac, with Ollama)
- `python -m assistant --wake` → say "hey Jarvis" → "Listening…" → "open Calculator" → it opens.
- "hey Jarvis" → "quit Calculator" → confirm question → say "no" → "Not run.". Then back to waiting.
- Talk normally for a minute without the wake word → it doesn't wake.
- `ASSISTANT_WAKE_WORD=nonsense python -m assistant --wake` → clear message, push-to-talk still works.
- `git status` → no audio, no model files.
