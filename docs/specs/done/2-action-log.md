# Action log  (#2)
Status: done · Owner: Ubald (builds), Koze (spec) · Area: safety · Tests: `tests/test_log.py`

## Goal
Every tool call the assistant decides on is written to a log file, whether or not it ran, with what happened.
The user can open the file and see exactly what the assistant did and when.
As a user, I want a log of every action the assistant took, so that I can review or undo it.

## In plain words
After the brain picks an action and the confirm step (#1) says yes or no, this step writes one line to a file:
when, what you said, which action, with which details, did you approve, and what came out. It's like a
receipt roll. New term, **append-only**: lines are only ever added at the end, never changed or deleted by the
app, so the history can be trusted.

## Acceptance criteria
1. [x] `log_action(...)` in `assistant/safety.py` appends one line to `logs/actions.jsonl` (one JSON object
       per line). The `logs/` folder is created if missing.
2. [x] Each line has: `time` (ISO 8601, local time with offset), `transcript` (what the user said/typed),
       `tool`, `args` (in full, nothing shortened), `confirmed` (true / false / null for non-destructive
       tools that needed no question), `result` (executor output or error text).
3. [x] A declined destructive call is logged too (`confirmed: false`, `result` says it did not run).
4. [x] Existing lines are never rewritten: two calls → two lines, the first one unchanged.
5. [x] A line that can't be written (disk full, no permission) does not crash the assistant; it prints a
       warning instead. The action itself is not undone.
6. [x] Tests (use a temp folder, never the real `logs/`): one call → one line; declined call → one line with
       `confirmed: false`; two calls → two lines in order; every field from 2 is present.

## Affected code
- `assistant/safety.py`: new `log_action` next to `confirm` from #1 (PR #30; both add the file, keep both sides)
- Caller: the main loop (#10) calls it after the executor; until #10, only tests call it
- `.gitignore`: `logs/` is already there, nothing to add
- Contract change: none
- Safety: destructive tools still confirmed; the log only records, it never decides

## Out of scope
- Undo. The log gives you what you need to undo by hand; an undo command is later work.
- Log rotation, a size cap, a viewer, SQLite.
- Logging brain answers that aren't tool calls (plain chat replies, rejections).

## Reviews
- Reviewer (behaviour): criteria 1-6 met by code and tests, no out-of-scope work. Left: criterion 3's "did not
  run" result text comes from the caller, #10 must pass it.
- Reviewer (safety): append-only open mode, write failures only warn, logs/ git-ignored, tests use tmp_path. Left: none.
- Reviewer (contract): tools.json unchanged. Left: none.

## Notes
- Decisions (Koze): JSONL over SQLite: standard library only, readable in any editor, append-only by nature.
- Decisions (Koze): declined calls are logged too, because a refused `run_shell` is exactly what you want to review.
- Privacy: the log holds what you said, in full. It stays local and git-ignored, never committed.
- Tests: `tests/test_log.py` (4 tests); suite 47 passed on this branch (without #1).

## Manual check (no model needed)
- Run `python -c "from assistant.safety import log_action; log_action(transcript='open safari', tool='open_app', args={'name': 'Safari'}, confirmed=None, result='ok')"`
  → `tail -1 logs/actions.jsonl` shows one JSON line with all six fields. Run it again → two lines.
