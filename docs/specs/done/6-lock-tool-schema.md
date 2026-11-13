# Lock the tool schema v1  (#6)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: contract · Tests: `tests/test_contract.py`

## Goal
One agreed list of the actions the assistant can take, so the brain and the executors can be built in parallel.
As a team, we want `assistant/tools.json` locked at v1, so that nobody builds against a tool that later changes.

## In plain words
The model can't touch the computer itself. It can only *choose* from a menu of actions we give it, and fill in the
blanks ("open_app, name = Safari"). `tools.json` is that menu. Each entry has a name, a one-line description the
model reads to decide, the blanks it must fill, and a `destructive` flag: when it is true, the app asks you "are you
sure?" before doing it. New term, **tool calling**: the model answers with a structured choice from the menu
instead of free text.

## Acceptance criteria
1. [x] `tools.json` has exactly six tools: `open_app`, `open_url`, `web_search`, `close_app`, `download_file`,
       `run_shell`.
2. [x] `destructive` is `false` for `open_app`, `open_url`, `web_search`; `true` for `close_app` (may lose unsaved
       work), `download_file` (writes to disk), `run_shell` (runs anything).
3. [x] Every tool has a description of one sentence, in plain words, saying when to use it, with an example.
       No two descriptions overlap (e.g. `open_url` = website, `open_app` = installed program, `web_search` = a phrase).
       macOS only: no Windows wording (no PowerShell, no Notepad); `run_shell` runs `zsh`.
4. [x] Every argument is a simple string a 7B model can fill from speech; every tool has at least one `required`
       argument; optional arguments state their default in the description.
5. [x] A test fails if a tool is added, removed or renamed without updating the test, or if a destructive flag
       changes (so a contract change can't slip in silently).
6. [x] A test checks every entry is valid Ollama tool format plus the one extra `destructive` key.
7. [x] Both approve the PR (label `contract`).

## Affected code
- `assistant/tools.json`
- `tests/test_contract.py`
- Contract change: **yes** → PR labelled `contract`, Koze approves
- Safety: destructive tools still confirmed (enforced later by #1)

## Out of scope
- Implementing any tool (#3 Windows, #9 macOS); the Ollama client (#7); measuring tool choice accuracy (#8).
- More tools (volume, notes, email). Add them in a later contract PR once v1 works end to end.

## Reviews
- Reviewer (behaviour): approve. Criteria 1-6 met by `tools.json` and `tests/test_contract.py`; criterion 7 pending Koze. Left: the one-sentence and "optional default" rules of 3 and 4 are not tested, only checked by eye.
- Reviewer (safety): approve. Destructive flags match criterion 2 and are test-locked. Left: #9 must handle `open_url` values with no scheme (the example is `youtube.com`) and pass them as list args, not `shell=True`; arguments are validated in #1/#9.
- Reviewer (contract): approve. The change is declared in the spec; PR needs the `contract` label and Koze's approval. Left: none.

## Notes
- Decisions (Koze, 2026-11-11): v1 = the 3 draft tools + `open_url`, `web_search`, `close_app`. `run_shell` stays
  in v1, always confirmed: flexible for the demo and a concrete case for the paper's ethics section.
- Decision (Koze, 2026-11-11): v1 is macOS-only (both on Macs, nobody can test Windows). #3 closed.
- Tests: `tests/test_contract.py` (3 tests: v1 lock, Ollama format + `destructive`, macOS-only wording)
- Manual check (Ubald, 2026-11-12, `qwen2.5:7b-instruct`): 6/6 correct tool, sensible arguments
  ("quit Word" → `close_app` `Microsoft Word`; the download filled the default `dest` = `Downloads`). No misses for #8.
- Criterion 7 is ticked in the PR itself (`tests/test_docs.py` needs every box ticked in `done/`): it is met when Koze
  approves and merges this `contract` PR; this spec only reaches `main` that way.

## Manual check (Ubald, needs Ollama)
- Send each phrase to `qwen2.5:7b-instruct` on `/api/chat` with the six tools (`destructive` key removed) → expect:
  "open Spotify" → `open_app`, "go to youtube.com" → `open_url`, "search for the weather in Geel" → `web_search`,
  "quit Word" → `close_app`, "download https://example.com/a.pdf" → `download_file`, "list my desktop files" →
  `run_shell`. Note any misses in Notes; they feed #8, they don't block this PR.
