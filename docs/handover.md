# Handover — current state

2026-11-09 · repo set up, no assistant code yet.

## State
- Spec flow, CI (pytest), labels and the project board are in place.
- `assistant/tools.json` is a **draft** (3 tools). Locking it is the first issue, and both of us work on it.

## Next steps
1. Both: lock the tool schema (contract issue), first sync.
2. Koze: Ollama tool-calling client + reliability test on our real commands.
3. Ubald: confirmation step + action log, then Windows executor.
4. First demo target: typed text → tool call → executed on one OS → printed result (end-to-end CLI issue).
