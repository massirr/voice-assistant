# Ollama tool-calling client  (#7)
Status: in progress · Owner: Ubald (builds), Koze (spec) · Area: brain · Tests: `tests/test_brain.py`

## Goal
`brain.py` turns one typed command into either a checked tool call (name + arguments) or a plain answer, using a
local model through Ollama's `/api/chat`. It decides, it never executes.
As a user, I want my typed command turned into a tool call, so that the assistant knows what to do.

## In plain words
This is the "brain" step: text in, decision out. We send the model the command plus the menu from `tools.json`;
it answers "use open_app with name = Safari" or just replies in words. Small models sometimes invent a tool or
leave a blank empty, so the brain checks the answer against the menu and refuses anything that doesn't match.
New term, **validation**: checking an answer against fixed rules before trusting it.

## Acceptance criteria
1. [ ] `brain.py` sends the command + all `tools.json` tools to Ollama `/api/chat`, with the `destructive` key
       removed from each tool (Ollama gets plain Ollama tool format).
2. [ ] Model, host and timeout come from env vars with defaults: `qwen2.5:7b-instruct`, `http://localhost:11434`.
       `num_ctx` is set explicitly in the request.
3. [ ] Result is one of: a **tool call** (name + arguments dict), a **plain answer** (text), or a **rejection**
       (reason). Callers can tell them apart without parsing strings.
4. [ ] Rejected, never passed on as a tool call: unknown tool name; missing `required` argument; argument not in
       the tool's `properties`; argument that isn't a string; empty string for a required argument.
5. [ ] More than one tool call in one answer → rejection (v1 = one action per command).
6. [ ] Ollama unreachable, timeout, or a non-200 → a clear error result, no crash, no tool call.
       A 400 because the model has no tool support → retry once without `tools`, return the plain answer.
7. [ ] Tests mock Ollama (no model, no network) and cover each criterion; `pytest` stays green in CI.

## Affected code
- `assistant/brain.py` new (to confirm), `tests/test_brain.py` new
- Contract change: none. Reads `tools.json`, never writes it.
- Safety: the brain doesn't execute; destructive tools are still confirmed later (#1).

## Out of scope
- Confirmation (#1), action log (#2), executing (#9), the typed-text CLI (#10), voice (#11).
- Multi-step loops (feed a tool result back to the model). Later, if #8 shows we need it.
- Comparing models: that's #8.

## Reviews
- Reviewer: <finding> → criteria …. Left: <none>

## Notes
- Decisions (Koze, to confirm at sync): one tool call per command (criterion 5); no LangChain (ADR 0001);
  HTTP client is the builder's choice, the fewer new dependencies the better.
- Tests: `tests/test_brain.py` (n tests)

## Manual check (Ubald's machine, Ollama running)
- `python -c "from assistant.brain import decide; print(decide('open Safari'))"` → tool call `open_app`, name=Safari
- `decide('search for the weather in Geel')` → `web_search`, query contains "weather in Geel"
- `decide('what is 2 plus 2')` → plain answer, no tool call
- Stop Ollama, run again → clear error result, no traceback
