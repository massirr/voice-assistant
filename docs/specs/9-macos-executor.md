# macOS executor  (#9)
Status: in progress · Owner: Ubald (builds), Koze (spec) · Area: executor-mac · Tests: `tests/test_executor_mac.py`

## Goal
All six tools in `tools.json` actually do something on a Mac and return a short text result.
As a Mac user, I want the tools from tools.json to work on macOS.

## In plain words
The brain decides *what* to do, the confirm step (#1) checks risky actions; this is the part that *does* it:
opens Safari, quits Word, downloads a file. It uses the Mac's own commands (`open`, `osascript`, `zsh`). New term,
**injection**: if the model's text is pasted straight into a command, a crafted name like `x"; rm -rf ~` could run
extra commands. So every value is handed over as a separate argument, never glued into a command string.

## Acceptance criteria
1. [ ] `run(call)` in `assistant/executors/mac.py` takes a tool call from the brain (#7) and returns
       ok/failed + a short text result. It never asks the user anything: confirm (#1) runs before it.
2. [ ] Every command is a list (`subprocess.run([...])`), never `shell=True`, except `run_shell`.
3. [ ] `open_app`: `open -a <name>`. App not found → failed, with a readable message.
4. [ ] `open_url`: no scheme (`youtube.com`) → `https://` added. Only `http`/`https` are opened; anything else
       (`file:`, `javascript:`) → failed.
5. [ ] `web_search`: opens the default browser on a DuckDuckGo search, query URL-encoded.
6. [ ] `close_app`: quits via `osascript`, the app name passed as an argument to the script, not pasted into it.
7. [ ] `download_file`: only `http`/`https`; saves to `~/<dest>` (default `Downloads`); `dest` must stay inside the
       home folder (`../` → failed); an existing file is never overwritten (→ failed); timeout on the download.
8. [ ] `run_shell`: `zsh -c <command>` with a minimal environment (`PATH`, `HOME`), 30 s timeout, output (stdout +
       stderr) capped at 2000 characters, exit code in the result.
9. [ ] Unknown tool name → failed, nothing runs.
10. [ ] Tests with `subprocess` and the network mocked: one per criterion 3–9, plus "no list built with
        `shell=True`" for the five non-shell tools. Nothing really opens, quits or downloads in tests.

## Affected code
- `assistant/executors/mac.py` (new) (to confirm)
- Contract change: none
- Safety: destructive tools still confirmed (by #1, before `run` is called; wired together in #10)

## Out of scope
- Windows (#3). Confirmation and logging (#1, #2). Download progress, resuming, file-type checks.

## Reviews
- Reviewer:

## Notes
- Decisions (Koze): DuckDuckGo for `web_search` (no account, no tracking); change the one URL if we prefer Google.
- Decisions (Koze): `run_shell` caps from the OpenJarvis review in `docs/handover.md`.
- Tests: `tests/test_executor_mac.py` (~10 tests)

## Manual check (Ubald's Mac, no model needed)
- `python -c "from assistant.executors.mac import run; ..."` with a hand-written call for each tool:
  `open_app Safari` → Safari opens · `open_url youtube.com` → browser opens it · `close_app Safari` → Safari quits ·
  `download_file https://example.com` → file in ~/Downloads · `run_shell "echo hi"` → result contains `hi`.
