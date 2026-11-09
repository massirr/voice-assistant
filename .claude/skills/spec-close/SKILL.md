---
name: spec-close
description: Finish an issue inside its PR - tick the spec, record the review, move it to done/, update the handover, security-check, open the PR. Use when the work for an issue is built, tested and reviewed.
---
# Spec close

In this order, on the issue's branch:

1. **Verify first:** `pytest` green, and the spec's Manual check done.
2. **Spec** `docs/specs/<n>-<slug>.md`: set `Status: done`; tick every criterion that is met (`[x]`). One not met →
   leave it, say why under Notes, tell the owner; don't close silently. Fix "(to confirm)" paths to the real files.
   Paste the closing lines of the `reviewer` agent into Reviews, fill Notes → Tests.
3. `git mv docs/specs/<n>-<slug>.md docs/specs/done/` (`tests/test_docs.py` fails on unticked boxes there).
4. **Update** `docs/handover.md`: current state only, max ~40 lines, next steps per person. If the other person
   also changed it, merge both, keep it short.
5. Skill `security-check`, commit, open the PR with `Closes #<n>`, request review from the other person
   (`gh pr create --reviewer <them>`). Contract change → `--label contract`.
