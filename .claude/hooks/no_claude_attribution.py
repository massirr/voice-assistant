#!/usr/bin/env python3
"""PreToolUse hook: keep Claude attribution out of commits, PRs, issues and comments.

Claude Code passes the pending tool call as JSON on stdin. If the text that is about to be
published (commit message, PR/issue title or body, comment) contains Claude attribution, the
call is blocked (exit code 2) and the reason on stderr goes back to Claude so it can retry
without it.

Scope, on purpose:
- Bash: only commands that publish text (`git commit`, `gh pr|issue|api|release`).
- GitHub MCP tools: only the title / body / message fields, never file contents.
- Only attribution phrases are blocked, not the bare word "Claude": our docs legitimately talk
  about Claude as the optional cloud fallback. To forbid every mention, add r"\\bclaude\\b" below.

Standard library only. Works on macOS, Linux and Windows (Git Bash).
"""
import json
import re
import sys

FORBIDDEN = [
    r"co-authored-by:[^\n]*(claude|anthropic)",   # Co-Authored-By: Claude <noreply@anthropic.com>
    r"generated\s+(with|by)\b[^\n]*(claude|anthropic)",  # Generated with / by Claude Code
    r"claude[- ]session\s*:",                      # Claude-Session: https://claude.ai/code/...
    r"https?://claude\.(ai|com)/",                 # claude.ai / claude.com links (incl. session URLs)
    r"\bclaude\s+code\b",
    r"noreply@anthropic\.com",
]
FORBIDDEN_RE = [re.compile(p, re.IGNORECASE) for p in FORBIDDEN]

# Bash commands that publish text somewhere visible.
PUBLISHING_BASH = re.compile(r"\bgit\b[^\n|;&]*\bcommit\b|\bgh\s+(pr|issue|api|release)\b", re.IGNORECASE)
# Text fields of GitHub MCP tools. File contents (content / files) are deliberately not scanned.
TEXT_FIELDS = ("title", "body", "message", "commit_title", "commit_message", "comment")


def texts_to_check(tool_name: str, tool_input: dict) -> list:
    if tool_name == "Bash":
        command = str(tool_input.get("command", ""))
        return [command] if PUBLISHING_BASH.search(command) else []
    return [str(tool_input[f]) for f in TEXT_FIELDS if isinstance(tool_input.get(f), str)]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # not our payload; never block on a parse problem
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return 0
    for text in texts_to_check(str(payload.get("tool_name", "")), tool_input):
        for rx in FORBIDDEN_RE:
            match = rx.search(text)
            if match:
                sys.stderr.write(
                    "Blocked by .claude/hooks/no_claude_attribution.py: found "
                    f"{match.group(0)!r}. This project does not mention Claude in commits, PRs, "
                    "issues or comments. Remove the attribution (Co-Authored-By trailer, "
                    "'Generated with/by ...' line, claude.ai links, Claude-Session trailer) and try again.\n"
                )
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
