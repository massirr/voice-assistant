# Wake word with Porcupine  (#12)
Status: in progress · Owner: Ubald (builds), Koze (spec) · Area: voice · Tests: `tests/test_wake.py`

## Goal
`python -m assistant --wake`: the assistant listens all the time for one wake word; when it hears it, it starts the
same recording as push-to-talk (#11) and the command goes through the normal chain.
As a user, I want to say the wake word instead of pressing a key, so that the assistant works hands-free.

## In plain words
This is the "doorbell". A tiny local program (Porcupine) listens to the mic and only recognises one word. Nothing is
recorded or sent anywhere until it hears that word; then the normal recording (#11) starts. Pipeline: mic →
**wake word** → speech-to-text → brain → confirm → executor → speak. New term, **wake word**: a fixed word
("Jarvis") that switches the assistant from "waiting" to "listening to a command".

## Acceptance criteria
1. [ ] `--wake` listens continuously with Porcupine (local). On the wake word: a short signal (sound or
       "Listening…"), then the #11 recording → transcript → `handle()`. Afterwards it goes back to waiting.
2. [ ] Built-in keyword, default `jarvis`, changeable via env var, e.g. `ASSISTANT_WAKE_WORD` (to confirm). No
       custom `.ppn` file in this issue (they're git-ignored anyway, rule 4).
3. [ ] The access key comes only from the env var `PICOVOICE_ACCESS_KEY` (or `.env`, git-ignored). Never in code,
       tests, logs or error messages.
4. [ ] Key missing / invalid / Porcupine fails → one clear message, fall back to Enter push-to-talk (#11).
5. [ ] While waiting, audio frames are only passed to Porcupine and dropped: nothing is stored or logged.
6. [ ] While a destructive call waits for its typed confirmation, the wake word is not listened for; the
       confirmation still can't be skipped.
7. [ ] Mic is released cleanly between wake listening and recording (no "device busy"); Ctrl-C ends without traceback.
8. [ ] `--wake` implies `--voice` (and `--speak`, once #4 is on main).
9. [ ] Tests with Porcupine and the recorder faked: wake detected → recording → `handle()`; no key → fallback
       message; the key value never appears in output; destructive + "no" → executor not called.

## Affected code
- `assistant/voice.py`: wake listener next to the #11 recorder (to confirm: `pvporcupine` + `pvrecorder` or the
  same audio library as #11)
- `assistant/__main__.py`: `--wake` flag (to confirm)
- `requirements.txt`, `.env.example` with an empty `PICOVOICE_ACCESS_KEY=` (to confirm)
- Contract change: none
- Safety: destructive tools still confirmed (criteria 6, 9); key never committed (criterion 3)

## Out of scope
- A custom wake word ("Hey assistant"), voice confirmation, Windows, running on Koze's Mac (voice is Ubald's Mac only).

## Reviews
- Reviewer: …

## Notes
- Decisions (Koze, 2026-12-02): built-in keyword so no `.ppn` training is needed; key via env var only.
- Depends on #11: start after #11 is merged (`git pull origin main` on this branch first).
- Ubald needs a free Picovoice account for the access key (console.picovoice.ai); keep it in his `.env`.
- Run `security-check` before every commit on this branch: it's the one issue with a real secret.

## Manual check (Ubald's Mac, with Ollama)
- `PICOVOICE_ACCESS_KEY` set → `python -m assistant --wake` → say "Jarvis" → signal → "open Calculator" → it opens.
- "Jarvis" → signal → "quit Calculator" → confirm question → type "no" → "Not run.". Then back to waiting.
- `env -u PICOVOICE_ACCESS_KEY python -m assistant --wake` → clear message, push-to-talk still works.
- `git status` → no `.env`, no audio. `grep -r` for the key in the repo → nothing.
