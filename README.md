# voice-assistant

A local, voice-driven desktop assistant for macOS and Windows. Say the wake word, give a command
("open Safari", "download this file"), a local LLM running in Ollama picks the right action, the app
runs it and answers out loud. Nothing leaves your machine. Destructive actions always ask first.

Team project for *Artificial Intelligence* (Thomas More) by Koze (@massirr) and Ubald (@Ubald12).

- How it fits together and who owns what: [docs/architecture.md](docs/architecture.md)
- Where we are now: [docs/handover.md](docs/handover.md)
- Tasks: [project board](https://github.com/users/massirr/projects/5) · one issue = one branch = one PR

## Run the tests
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## How we work (spec-driven)
1. Pick an issue assigned to you from the board, move it to **In Progress**.
2. `git switch -c feat/<issue>-<slug>`
3. Non-trivial? Write the spec first (`/spec <issue>` in Claude Code) → `docs/specs/<issue>-<slug>.md`.
4. Build + test. `/reviewer` pass, then `/spec-close` → PR → the other person reviews and merges.
