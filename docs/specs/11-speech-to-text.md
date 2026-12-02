# Speech-to-text, push-to-talk  (#11)
Status: in progress · Owner: Ubald (builds), Koze (spec) · Area: voice · Tests: `tests/test_voice.py`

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
1. [ ] `python -m assistant --voice`: an empty Enter starts a recording; typed text still works as before. Without
       `--voice` nothing changes and Whisper is never imported or loaded.
2. [ ] Recording stops after ~1.5 s of silence, or gives up after ~5 s with no speech ("Didn't catch that.").
       A hard cap (~15 s) stops it in any case.
3. [ ] Whisper runs locally; language is auto-detected (English or Dutch). The transcript is printed
       ("Heard: …") and then handled by the same `handle()` as typed input, so `confirm` cannot be skipped.
4. [ ] The log line's `transcript` is the Whisper text.
5. [ ] Empty or blank transcript → "Didn't catch that.", nothing is sent to the brain, the loop continues.
6. [ ] The confirmation question for destructive tools is still answered by typing (voice confirm is out of scope).
7. [ ] Audio stays in memory; if a temp file is needed it is outside the repo and deleted afterwards (also on error).
       Nothing audio-related can end up in git.
8. [ ] No microphone / permission denied / model fails to load → one clear message, then fall back to typing.
9. [ ] Latency is measured: time from end of speech to transcript, printed with `--voice --timing` (or similar),
       and the numbers from the manual check are written under Notes.
10. [ ] Tests with recorder and transcriber faked: transcript → `handle()`; blank → brain not called; destructive
        transcript + "no" → executor not called; mic error → fallback; typed mode never imports the STT module.

## Affected code
- `assistant/voice.py` (new): record until silence, transcribe (to confirm: `faster-whisper` + `sounddevice`)
- `assistant/__main__.py`: `--voice` flag, Enter-to-talk (to confirm)
- `requirements.txt`: the STT packages; model choice via env var, e.g. `ASSISTANT_WHISPER_MODEL` (to confirm)
- Contract change: none
- Safety: destructive tools still confirmed (criteria 3, 6, 10)

## Out of scope
- Wake word (#12), speaking the result (#4), answering the confirmation by voice.
- Voice on Koze's Mac: it stays a typed client (rule 6). Windows (#3).

## Reviews
- Reviewer: …

## Notes
- Decisions (Koze, 2026-12-02): Enter starts, silence stops; English + Dutch auto-detect; voice runs on Ubald's Mac
  only. This week's order: #11 → #4 → #12 → #8. Fine-tuning (#14–16) becomes future work in the paper.
- Hints from the OpenJarvis review (handover): `faster-whisper` falls back from `float16` to `int8` on CPU.
- First run downloads the Whisper model; model files are never committed (rule 4).
- Latency (Ubald's Mac): …

## Manual check (Ubald's Mac, with Ollama)
- `python -m assistant --voice` → Enter → say "open Calculator" → "Heard: open Calculator", Calculator opens.
- Enter → say "zoek naar het weer in Geel" → Dutch transcript, a web search opens.
- Enter → say "quit Calculator" → confirm question → type "no" → "Not run.". Enter → stay silent → "Didn't catch that."
- `tail -3 logs/actions.jsonl` → transcripts are the spoken text. `git status` → no audio files.
