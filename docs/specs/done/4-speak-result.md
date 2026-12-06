# Speak the result  (#4)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: output · Tests: `tests/test_speak.py`

## Goal
With `--speak` the assistant says out loud what it printed: the result, an answer, "Not run.", an error, and the
confirmation question for destructive tools. macOS `say` only (v1 is macOS-only).
As a user, I want to hear the result spoken back, so that I don't have to look at the screen.

## In plain words
This is the "mouth": the last step of the pipeline. Whatever the assistant would print, it also reads aloud with
the voice built into macOS. Pipeline: mic → wake word → speech-to-text → brain → confirm → executor → **speak**.
New term, **TTS** (text-to-speech): software that turns written text into spoken audio.

## Acceptance criteria
1. [x] `python -m assistant --speak`: every message the loop prints for the user (result, answer, "Not run.",
       rejection/error message) is also spoken. Without `--speak` nothing is spoken and nothing changes.
2. [x] The confirmation question of a destructive tool is spoken in full *before* the typed answer is read; the
       answer is still typed. Speaking never counts as an answer and can't skip `confirm`.
3. [x] Long text (e.g. `run_shell` output) is cut: only the first ~200 characters are spoken, then
       "see the screen for the rest". The full text is still printed.
4. [x] `say` gets the text as a list argument (`subprocess.run(["say", text])`, no `shell=True`), so model output
       can't become a shell command.
5. [x] `say` missing or failing → one warning, the loop keeps going without speech. Never a crash.
6. [x] Voice choice via env var, e.g. `ASSISTANT_VOICE` (passed as `say -v`); unset → system default voice.
7. [x] Once #11 is on main: `--voice` turns `--speak` on too (whoever merges second wires this, and says so in the PR).
8. [x] Tests with `subprocess.run` faked: result spoken; confirm question spoken before `ask`; long text cut;
       `say` failure → warning, loop continues; no `--speak` → never called; argument is a list.

## Affected code
- `assistant/speak.py` (new): `check()` (is the voice installed?) and `speak(text, cut=True)`
- `assistant/__main__.py`: `--speak` flag; `tell()` prints + speaks every message, `ask()` speaks the confirm question
- Contract change: none
- Safety: destructive tools still confirmed (criteria 2, 4)

## Out of scope
- Windows `System.Speech` (#3, future work). Answering the confirmation by voice. Picking the voice by language.

## Reviews
- Reviewer (behaviour): criteria 1, 3-6, 8 met; 2 met except the spoken question was cut at 200 characters →
  fixed after review (question always spoken in full, test added). Left: criterion 7, wired by #11 (see Notes).
- Reviewer (safety): confirm can't be skipped, speech is never an answer, list args + `--` close the injection path.
  Left: none.
- Reviewer (contract): `tools.json` unchanged. Left: none.

## Notes
- Decisions (Koze, 2026-12-02): macOS `say` only; off unless `--speak`/`--voice`; confirm stays typed.
- Built from `main` in parallel with #11; `say` is not a model, so this one also works on Koze's Mac.
- Dutch voice: `ASSISTANT_VOICE=Xander` works; the model often answers in English anyway, which Xander reads with a
  Dutch accent. Picking the voice by language stays out of scope.
- `say -v Unknown` exits 0 and silently uses the default voice, so `check()` validates `ASSISTANT_VOICE` against
  `say -v '?'` at startup.
- Criterion 7: #4 merges before #11, so by the rule in the criterion the #11 PR wires `--voice` → `--speak` and
  says so.
- Manual check done on Ubald's Mac (Calculator): result spoken; confirm question spoken before the typed "no" →
  "Not run." spoken; `ASSISTANT_VOICE=Doesnotexist` → one warning, typed loop works.
- Tests: `tests/test_speak.py` (8 tests + voice check cases).

## Manual check (Ubald's or Koze's Mac)
- `python -m assistant --speak` → "open Calculator" → you hear the result.
- "quit Calculator" → you hear the confirm question before typing → "no" → you hear "Not run.".
- `ASSISTANT_VOICE=Doesnotexist python -m assistant --speak` → one warning, typed loop still works.
