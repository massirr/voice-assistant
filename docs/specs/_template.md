# <title>  (#<issue>)
Status: in progress · Owner: <Koze|Ubald> · Area: <voice|brain|executor-mac|executor-windows|safety|output|contract> · Tests: <file>

## Goal
2–3 sentences: what changes, what the user can now say/do.
As a …, I want …, so that ….

## In plain words
<!-- 3–5 lines for someone who isn't technical: what this piece does, where it sits in the pipeline
(mic → wake word → speech-to-text → brain → confirm → executor → speak), and one new term explained. -->

## Acceptance criteria
<!-- numbered so Reviews can point at them; skill spec-close ticks them -->
1. [ ] Given … when … then …
2. [ ] Tests cover each criterion.

## Affected code
<!-- written from intent, not from reading code; mark guesses "(to confirm)" -->
- `assistant/…` (to confirm)
- Contract change: none | yes → PR labelled `contract`, other person approves
- Safety: destructive tools still confirmed

## Out of scope
-

## Reviews
<!-- closing lines of agent `reviewer`, plus the teammate's PR review -->
- Reviewer: <finding> → criteria 1, 3. Left: <accepted leftover or none>

## Notes
- Decisions (by whom):
- Tests: `<test file>` (n tests)

## Manual check
- Run `…` → say/type "…" → expect …
