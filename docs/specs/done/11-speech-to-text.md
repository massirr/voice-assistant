# Speech-to-text, push-to-talk  (#11)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: voice · Tests: `tests/test_voice.py`

## Goal
`python -m assistant --voice`: press Enter, speak a command, and it goes through the same chain as a typed one
(brain → confirm → executor → log). Speech is turned into text locally with Whisper, English and Dutch.
As a user, I want to speak my command instead of typing it, so that the assistant works hands-free later (#12).

## In plain words
This is the "ears". You press Enter, talk, and stop talking; the program notices the silence, stops recording, and
a speech model (Whisper) on the same Mac writes down what you said. That text is handled exactly like a typed
command. New term, **transcript**: the written text of what was said. Pipeline: mic → (wake word, #12) →
**speech-to-text** → brain → confirm → executor → (speak, #4).

## Acceptance criteria
1. [x] `python -m assistant --voice`: an empty Enter starts a recording; typed text still works as before. Without
       `--voice` nothing changes and Whisper is never imported or loaded.
2. [x] Recording stops after ~1.5 s of silence, or gives up after ~5 s with no speech ("Didn't catch that.").
       A hard cap (~15 s) stops it in any case.
3. [x] Whisper runs locally; language is auto-detected (English or Dutch). The transcript is printed
       ("Heard: …") and then handled by the same `handle()` as typed input, so `confirm` cannot be skipped.
4. [x] The log line's `transcript` is the Whisper text.
5. [x] Empty or blank transcript → "Didn't catch that.", nothing is sent to the brain, the loop continues.
6. [x] With `--voice`, the confirmation question for destructive tools is answered by voice: after the question
       the mic records the answer, "Heard: …" is printed, and only exactly "yes", "ja" or "yeah" approves
       (case and end punctuation ignored). Anything else ("no", "yes please", a misheard word) does not approve.
       Silence or a mic error → the question is asked again, typed. A spoken answer never skips `confirm`.
       *(Changed by Ubald, 2026-12-06: was "still typed, voice confirm out of scope"; see Notes.)*
7. [x] Audio stays in memory; if a temp file is needed it is outside the repo and deleted afterwards (also on error).
       Nothing audio-related can end up in git.
8. [x] No microphone / permission denied / model fails to load → one clear message, then fall back to typing.
9. [x] Latency is measured: time from end of speech to transcript, printed with `--voice --timing` (or similar),
       and the numbers from the manual check are written under Notes.
10. [x] Tests with recorder and transcriber faked: transcript → `handle()`; blank → brain not called; destructive
        transcript + "no" → executor not called; mic error → fallback; typed mode never imports the STT module.

## Affected code
- `assistant/voice.py` (new): `load()`, `record()` (until silence), `transcribe()` with `faster-whisper` + `sounddevice`
- `assistant/__main__.py`: `--voice`, `--timing`; empty Enter = talk; `ask()` takes a spoken yes/no; `--voice` → `--speak`
- `requirements.txt`: `faster-whisper`, `sounddevice`, `numpy`; model via `ASSISTANT_WHISPER_MODEL` (default `small`)
- Contract change: none
- Safety: destructive tools still confirmed (criteria 3, 6, 10); a spoken answer goes through the same `confirm`

## Out of scope
- Wake word (#12). Speaking itself is #4 (`--voice` turns it on, #4 criterion 7).
- Voice on Koze's Mac: it stays a typed client (rule 6). Windows (#3).

## Reviews
- Reviewer (Behaviour): all criteria met; criterion 9 numbers now in Notes.
- Reviewer (Safety): first pass found a missing `OSError` catch when PortAudio is absent (fixed). Second pass, after
  the voice confirm: a spoken "Y." became "y", which `confirm` accepts → fixed, `ask()` now returns only "yes" or
  "no"; any mic/model error during an answer falls back to typing. Left: a bystander or Whisper hallucinating
  "Yeah" from noise can approve; accepted, inherent to voice confirm.
- Reviewer (Contract): `tools.json` untouched.

## Notes
- Decisions (Koze, 2026-12-02): Enter starts, silence stops; English + Dutch auto-detect; voice runs on Ubald's Mac
  only. This week's order: #11 → #4 → #12 → #8. Fine-tuning (#14–16) becomes future work in the paper.
- Hints from the OpenJarvis review (handover): `faster-whisper` falls back from `float16` to `int8` on CPU.
- First run downloads the Whisper model; model files are never committed (rule 4).
- Latency (Ubald's Mac, M1 Pro, `small`, int8 on CPU): ~1.4–1.5 s from end of recording to transcript, plus the
  1.5 s silence wait that ends the recording. MPS (Apple GPU) was not faster and is experimental, so CPU stays.
- Known mishearing: "quit Calculator" once came out as "Quick Calculator" (the brain then answers, nothing runs).
- Voice confirm (criterion 6, changed 2026-12-06 at Ubald's request; Koze's 2026-12-02 decision was "typed"):
  real Whisper on single words: "yes" → "Yes." (approves), "ja" → "Yeah" (so "yeah" approves too), "nee" → "me",
  "no" → "No.", "yes please" → "Yes please." (none of those approve). Answer with one word.
- Tests: `tests/test_voice.py` (mic, Whisper, `say` faked) + the shared `chain` fixture in `tests/conftest.py`.
- Manual check: transcription tested with real Whisper on Mac-voice audio files. **The run with Ubald's own voice
  is still to do before merge** (speaker → mic playback was too quiet to trigger the recorder).

## Manual check (Ubald's Mac, with Ollama)
- `python -m assistant --voice` → Enter → say "open Calculator" → "Heard: open Calculator", Calculator opens.
- Enter → say "zoek naar het weer in Geel" → Dutch transcript, a web search opens.
- Enter → say "quit Calculator" → confirm question is spoken → say "no" → "Not run.". Again, say "yes" → it quits.
- Enter → stay silent → "Didn't catch that."
- `tail -3 logs/actions.jsonl` → transcripts are the spoken text. `git status` → no audio files.
