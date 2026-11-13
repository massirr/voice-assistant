#!/usr/bin/env bash
# PostToolUse: after Claude writes/edits a .py file, ruff formats it and fixes what it can.
# Unfixable lint issues go back to Claude (exit 2) so it fixes them. No ruff installed -> do nothing.
f=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)
case "$f" in *.py) ;; *) exit 0 ;; esac
ruff="$CLAUDE_PROJECT_DIR/.venv/bin/ruff"
[ -x "$ruff" ] || ruff=$(command -v ruff) || exit 0
"$ruff" check -q --fix "$f" >&2; rc=$?
"$ruff" format -q "$f"
[ $rc -eq 0 ] || exit 2
