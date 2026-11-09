---
name: security-check
description: Pre-commit / pre-PR checklist for voice-assistant (secrets, recordings, model files, destructive-tool safety). Use before every commit or PR.
---
# Security check

```bash
git status --short
git diff --cached --name-only | grep -Ei '\.env$|\.(wav|mp3|m4a|gguf|bin|onnx|ppn)$|\.venv/|\._|\.DS_Store' && echo "STOP"
git diff --cached | grep -Ei 'access_?key\s*[=:]\s*["'"'"'][^"'"'"']+|api_?key\s*[=:]\s*["'"'"'][^"'"'"']+|sk-[a-z0-9]{20,}' && echo "CHECK"
```
Checklist:
- [ ] No keys/tokens in the diff (env vars / `.env` only).
- [ ] No audio recordings or model files committed.
- [ ] Every tool that deletes, overwrites, sends, buys or runs arbitrary shell is `"destructive": true` in `tools.json`.
- [ ] Executors never build shell commands by pasting model output into a string: pass arguments as a list
      (`subprocess.run([...])`, no `shell=True`) unless the tool *is* `run_shell` (which is destructive).
- [ ] Confirmation cannot be skipped by a flag or env var.
Report findings; fix before committing.
