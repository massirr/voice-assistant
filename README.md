# voice-assistant

A local, voice-driven desktop assistant for macOS (Windows is future work). Say the wake word, give a command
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
1. **Koze** creates `feat/<issue>-<slug>`, writes the spec (`/spec <issue>` in Claude Code), pushes the branch.
2. **Ubald** builds and tests on that branch (he runs the models, see [docs/setup.md](docs/setup.md)).
3. Ubald runs the `reviewer` agent, then `/spec-close` → PR.
4. **Koze** reviews and merges.
