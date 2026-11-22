# Confirmation step for destructive tools  (#1)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: safety · Tests: `tests/test_safety.py`

## Goal
Before a tool marked `"destructive": true` in `tools.json` runs, the user sees exactly what will happen and must
say yes. Anything other than a clear yes means no. Non-destructive tools pass straight through.
As a user, I want to confirm before anything destructive runs, so that a model misfire can't delete or download
the wrong thing.

## In plain words
The brain (#7) only *suggests* an action. This step sits between the suggestion and the doing: for risky actions
(quit an app, download, run a shell command) it asks "Run zsh command `rm -rf ~/x`? yes/no" and waits. If you
don't clearly say yes, nothing happens. New term, **fail closed**: when in doubt (no answer, garbled answer,
error), the safe choice, not running, wins.

## Acceptance criteria
1. [x] `confirm(call, ask)` in `assistant/safety.py` takes a tool call from the brain (#7) and a function that
       asks the user a question and returns the answer. It returns run / don't run. (`ask` is typed input now,
       speech later, a fake in tests.)
2. [x] Whether a tool is destructive is read from `tools.json`, not from a list in the code. A tool name not in
       `tools.json` is never approved.
3. [x] Non-destructive tool → approved without asking.
4. [x] Destructive tool → the question names the action and **every** argument in full, e.g.
       `run_shell: command = "rm -rf ~/x"`. Nothing shortened, so what you approve is what runs.
5. [x] Only `yes` / `y` (any case, surrounding spaces ignored) approves. Anything else, empty answer, or `ask`
       raising an error (Ctrl-C, end of input, mic failure) → not approved, no crash.
6. [x] Every destructive call asks again: no "remember my answer", no "yes to all".
7. [x] Nothing skips the question: no flag, argument, env var or config. A test sets env vars like `ASSUME_YES=1`
       and `CI=true` and checks it still asks (CLAUDE.md hard rule 2).
8. [x] Tests with a fake `ask` cover each criterion; no model needed.

## Affected code
- `assistant/safety.py` new, `tests/test_safety.py` new
- Contract change: none. Reads `tools.json` (the `destructive` key), never writes it.
- Safety: this *is* the safety step; criterion 7 is hard rule 2.

## Out of scope
- Wiring it into the typed CLI (#10) and speaking the question (#4, #11).
- The action log (#2), even though it will record approvals and refusals later.
- Executing the tool (#9).

## Reviews
- Reviewer (behaviour): all criteria 1-8 met; two small fail-closed hardening points → fixed: non-dict
  arguments refuse without crash (criterion 5), a tool without the `destructive` key counts as destructive
  (criterion 2), both tested. Left: none.
- Reviewer (safety): no bypass path found, destructive tools are always confirmed. Left: none.
- Reviewer (contract): `tools.json` unchanged. Left: none.

## Notes
- Decisions (Koze, to confirm at sync): yes = only `yes`/`y`, everything else is no (criterion 5); the user's
  answer is not logged here, that's #2.
- Tests: `tests/test_safety.py` (10 tests, 34 cases with parametrize); suite 74 passed.

## Manual check (any machine, no model)
- `python -c "from assistant.safety import confirm; from assistant.brain import ToolCall; print(confirm(ToolCall('run_shell', {'command': 'ls ~/Desktop'}), input))"`
  → shows `run_shell: command = "ls ~/Desktop"` → type `y` → approved; run again, type `sure` → not approved
- Same with `ToolCall('open_app', {'name': 'Safari'})` → approved without a question
