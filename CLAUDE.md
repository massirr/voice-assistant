# voice-assistant — notes for Claude Code

Team project (Artificial Intelligence, Thomas More, Elke Boonen) by **Koze (`massirr`)** and **Ubald (`Ubald12`)**.
A local, voice-driven desktop assistant: wake word → speech-to-text → a **local LLM via Ollama** picks a tool →
the app runs it on macOS or Windows → the result is spoken back. Exam deliverable: project + paper + oral defense.
**Current state and next steps: `docs/handover.md`** (read it first).

## HARD RULES
1. **`assistant/tools.json` is the contract between us.** Changing it is an API change: label the PR `contract`,
   and the *other* person must approve it. Never change it inside an unrelated PR.
2. **Destructive tools (`"destructive": true`) always ask for confirmation** before running. No flag, env var or
   "it's only a test" skips this. A small local model *will* pick the wrong tool sometimes.
3. No secrets (API keys, Porcupine access key) in code or commits: environment variables / `.env` (git-ignored).
4. Never commit audio recordings, model files (`*.gguf`, `*.bin`, `*.onnx`, `*.ppn`), `.venv/`, `._*`, `.DS_Store`.
5. Never push to `main` directly, never force-push `main`.
6. **No model runs on Koze's machine** (8 GB RAM). Ollama, Whisper, fine-tuning, reliability runs: Ubald's machine
   (32 GB) only. Never suggest `ollama pull/run` or installing a model to Koze. Tests mock Ollama, so `pytest` and
   CI run anywhere without a model.

## How we work together
- **Koze specs, Ubald builds, Koze merges.** Koze writes the spec (skill `spec`) and pushes it on the branch
  `feat/<issue>-<slug>` → Ubald builds, runs and tests on that branch, then `reviewer` agent + `spec-close` and opens
  the PR → Koze reviews and merges. CI green first. Ubald reviews only `contract` PRs and Koze's own doc PRs.
- Both of us are on macOS. Nobody has Windows yet, so `area:executor-windows` (#3) has no tester (open question).
- **Understand, but don't block on it.** Every spec has an "In plain words" section and every PR says what changed in
  one plain sentence. Either of us may merge work we only half understand yet; we catch up at the sync.
- Skill `security-check` before every commit.
- Short sync (10 min) per work session: what I touched, what I touch next, contract changes coming.
- **One fact, one place**: link instead of copying.

## Map
| Need | Look in |
|---|---|
| Pipeline, who owns what, module layout | `docs/architecture.md` |
| Setting up Ubald's machine (the one that runs models) | `docs/setup.md` |
| Why Ollama native tool calling, not LangChain ReAct | `docs/decisions/0001-ollama-native-tool-calling.md` |
| What we did in class before this project | `docs/class-log.md` |
| The tool contract | `assistant/tools.json` |

## Stack and commands
- Python 3.11+, Ollama (`qwen2.5:7b-instruct` default, `llama3.1:8b-instruct` to compare), pytest.
- Setup: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Test: `pytest`
