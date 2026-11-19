# End-to-end CLI, demo 1  (#10)
Status: in progress · Owner: Ubald (builds), Koze (spec) · Area: brain, safety · Tests: `tests/test_cli.py`

## Goal
`python -m assistant` lets you type a command; the whole chain runs (brain → confirm → executor → log) and the
result is printed. This is the first demo: everything except voice.
As a team, we want the whole chain working without voice first, so that we can test the brain and executors together.

## In plain words
Until now each piece works alone. This connects them: you type "open Safari", the brain (#7) picks `open_app`,
the confirm step (#1) asks first if it's risky, the executor (#9) does it, the log (#2) records it, and you see
what happened. Voice (#11, #12) later replaces the keyboard; the rest stays the same. New term, **REPL**
(read-eval-print loop): a program that keeps reading a line, handling it, and printing the result.

## Acceptance criteria
1. [ ] `python -m assistant` shows a prompt, reads one line at a time, and handles it. `quit`, `exit`, Ctrl-D or
       Ctrl-C ends it cleanly (no traceback).
2. [ ] Brain returns a tool call → `confirm` (#1) → if approved, `run` (#9) → print the result → `log_action` (#2).
       The order is fixed in one place; there is no path from brain to executor that skips `confirm`.
3. [ ] Declined → prints "Not run." and is logged with `confirmed: false`; the executor is not called.
4. [ ] Brain returns a plain answer → it's printed. A rejection or error → a short message is printed. Nothing
       runs, and the loop keeps going.
5. [ ] An executor failure is printed and logged; the loop keeps going.
6. [ ] `ask` for `confirm` is typed input (`input()`); the confirmation question is printed in full.
7. [ ] Tests with the brain and executor faked: safe call runs and is logged; destructive call + "no" → executor
       never called; destructive call + "yes" → runs; brain error → loop continues; `quit` ends.

## Affected code
- `assistant/__main__.py` (new): the loop (to confirm)
- Uses `brain.decide` (#7), `safety.confirm` + `safety.log_action` (#1, #2), `executors/mac.run` (#9)
- Contract change: none
- Safety: destructive tools still confirmed; criterion 2 + the "no" test guard it

## Out of scope
- Voice in or out (#11, #12, #4). Windows (#3). Conversation memory between lines (each line stands alone).

## Reviews
- Reviewer:

## Notes
- Decisions (Koze): macOS only, as for all of v1; the issue's "Ubald's Windows machine" line is outdated.
- Build order: needs #1, #2, #9 merged first (#7 is on main).
- Idea for the sync, not in scope: Koze's Mac could run the CLI with `ASSISTANT_OLLAMA_HOST` pointing at
  Ubald's Ollama on the same network, so no model loads on Koze's machine.
- Tests: `tests/test_cli.py` (5 tests)

## Manual check (Ubald's Mac, with Ollama)
- `python -m assistant` → type "open Safari" → Safari opens, result printed, new line in `logs/actions.jsonl`.
- Type "quit Safari" → asked to confirm → type "no" → "Not run.", Safari stays open. Again, "yes" → Safari quits.
- Type "what is 2 plus 2" → an answer is printed, nothing runs. Type `quit` → program ends.
