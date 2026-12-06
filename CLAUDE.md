# voice-assistant — notes for Claude Code

Team project (Artificial Intelligence, Thomas More, Elke Boonen) by **Koze (`massirr`)** and **Ubald (`Ubald12`)**.
A local, voice-driven desktop assistant: wake word → speech-to-text → a **local LLM via Ollama** picks a tool →
the app runs it on macOS → the result is spoken back. Exam: the project + a 10-minute oral defense, no paper (`docs/class-log.md`).
**Current state and next steps: `docs/handover.md`** (read it first).

## HARD RULES
1. **`assistant/tools.json` is the contract between us.** Changing it is an API change: label the PR `contract`,
   and the *other* person must approve it. Never change it inside an unrelated PR.
2. **Destructive tools (`"destructive": true`) always ask for confirmation** before running. No flag, env var or
   "it's only a test" skips this. A small local model *will* pick the wrong tool sometimes.
3. No secrets (API keys, tokens) in code or commits: environment variables / `.env` (git-ignored).
4. Never commit audio recordings, model files (`*.gguf`, `*.bin`, `*.onnx`, `*.ppn`), `.venv/`, `._*`, `.DS_Store`.
5. Never push to `main` directly, never force-push `main`.
6. **No model runs on Koze's machine** (8 GB RAM). Ollama, Whisper, the wake word (`--voice`, `--wake`), fine-tuning, reliability runs: Ubald's machine
   (32 GB) only. Never suggest `ollama pull/run` or installing a model to Koze. Tests mock Ollama, so `pytest` and
   CI run anywhere without a model.

## How we work together
- **Koze specs, Ubald builds, Koze merges.** Koze writes the spec (skill `spec`) and pushes it on the branch
  `feat/<issue>-<slug>` → Ubald builds, runs and tests on that branch, then `reviewer` agent + `spec-close` and opens
  the PR → Koze reviews and merges. CI green first. Ubald reviews only `contract` PRs and Koze's own doc PRs.
- **v1 is macOS-only**: we both have Macs, nobody can test Windows. Windows (#3, closed) is future work.
- **Understand, but don't block on it.** Every spec has an "In plain words" section and every PR says what changed in
  one plain sentence. Either of us may merge work we only half understand yet; we catch up at the sync.
- Skill `security-check` before every commit.
- Short sync (10 min) per work session: what I touched, what I touch next, contract changes coming.
- **One fact, one place**: link instead of copying.

## Git rules (so we don't have to text about them)
- **New branch = fresh main:** `git switch main && git pull && git switch -c feat/<issue>-<slug>`.
- **One person pushes to a branch at a time.** Koze pushes the spec, then the branch is Ubald's until the PR is
  merged. Koze asks for spec changes in a PR comment and never pushes to it himself.
- **When `main` changes while you're on any branch:** on your branch run `git pull origin main` (not
  `git merge main`, the local `main` may be old), fix conflicts, `pytest`, push. Do it before opening the PR, and
  again whenever the PR says "out of date". Merge conflict in `docs/handover.md`: keep both sides, shorten.
- **Never rebase or force-push a branch someone else has pulled.** `git pull origin main` only adds a commit.
- **Merge only what was reviewed:** pushing after a review → say so in the PR, and the reviewer looks again.
- After merge: delete the branch (GitHub button), then `git switch main && git pull`.

## Map
| Need | Look in |
|---|---|
| Pipeline, who owns what, module layout | `docs/architecture.md` |
| Setting up Ubald's machine (the one that runs models) | `docs/setup.md` |
| Why Ollama native tool calling, not LangChain ReAct | `docs/decisions/0001-ollama-native-tool-calling.md` |
| What we did in class before this project | `docs/class-log.md` |
| The tool contract | `assistant/tools.json` |

## Stack and commands
- Python 3.11+, Ollama (`qwen2.5:7b-instruct` default, `llama3.1:8b` to compare, see `docs/decisions/0003-model-choice.md`), pytest.
- Setup: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Test: `pytest`
- Style (PEP 8, enforced in CI): a Claude Code hook ruff-formats every `.py` file Claude edits. Hand edits: format
  on save in the editor, or `ruff format . && ruff check --fix .` before pushing. Rules in `pyproject.toml`.
