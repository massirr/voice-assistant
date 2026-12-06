# Reliability test: local models on our real commands  (#8)
Status: done · Owner: Ubald (builds + runs), Koze (spec) · Area: brain · Tests: `tests/test_reliability.py`

## Goal
A fixed set of ~30 commands with the expected tool call, and a script that asks a model each one through the
brain (#7) and scores it. Run it on `qwen2.5:7b-instruct` and `llama3.1:8b-instruct`, record the numbers and the
chosen model in a decision record.
As a team, we want numbers on how often the local model picks the right tool, so that we can choose a model and
write about it in the paper.

## In plain words
An exam for the brain. We write ~30 commands with the right answer next to each ("open Spotify" → `open_app`,
name Spotify), let each model answer them, and count how many it gets right. Nothing is executed: we only check
what the model *would* do. New term, **test set**: a fixed list of questions with known answers, frozen so that
later results (other models, fine-tuning) can be compared fairly.

## Acceptance criteria
1. [x] A JSON file with ~30 commands, English and Dutch, each with the expected result: a tool + arguments, or
       "no tool" (plain answer/refusal). It covers: tool choice, argument precision, restraint (e.g. "what is 12
       times 7" → no tool), and all three destructive tools. Both wrong cases from test day 2026-12-01 are in it.
2. [x] Arguments are scored with simple, written-down rules: app names case-insensitive, URLs with/without
       `https://` and `www.`, search queries by required keywords. The rules are in the file or the script.
3. [x] A script runs every command through `brain.decide` for a given model (`ASSISTANT_MODEL` or a flag) and
       never calls `confirm` or an executor: nothing runs on the Mac.
4. [x] It prints per model: tool accuracy, full-call accuracy (tool + arguments), **destructive misfires** (a
       destructive tool picked where none was expected), errors/timeouts, median latency, and the failed commands.
5. [x] Each command is asked 3 times (small models aren't deterministic); a command counts as right only if all 3
       are right. Raw results are saved to a git-ignored file.
6. [x] `docs/decisions/0003-model-choice.md`: the table for both models, the chosen default, and why. Wrong
       answers go there too: they are input for the paper.
7. [x] Tests with `brain.decide` faked: scoring rules (right, wrong tool, wrong argument, no-tool), destructive
       misfire counted, executor never imported/called. CI needs no model.

## Affected code
- `eval/commands.json` + `eval/reliability.py`, run with `python -m eval.reliability --model <tag>`
- Uses `brain.decide` (#7) as is. `.gitignore`: `eval/results/` (raw results)
- Contract change: none. The test set uses the tool names from `tools.json` v1 and must change with it.
- Safety: nothing is executed (criterion 3)

## Out of scope
- Fine-tuning and the before/after (#14–16): future work this term. Voice errors (this tests typed text only).
- Changing the prompt or `tools.json` to fix failures: new issue(s) after the numbers are in.

## Reviews
- Reviewer (behaviour): all 7 criteria met. Left: an `Error` on a no-tool command scored as right → fixed after
  review (scored wrong now, test updated); llama tag wording (see Notes).
- Reviewer (safety): nothing executes, `confirm` and the executors are never touched. Left: none.
- Reviewer (contract): `tools.json` unchanged, test-set tool names validated against it. Left: none.

## Notes
- Decisions (Koze, 2026-12-02): ~30 commands, EN + NL, 3 repeats, two models; the set is frozen once merged.
- Structure follows the ToolCall-15 idea from the OpenJarvis review (handover): choice, arguments, restraint.
- Ubald pulls `llama3.1:8b-instruct` on his Mac for this (rule 6: never on Koze's).
- Results (2026-12-06, Ubald's M1 Pro): `qwen2.5:7b-instruct` 87% full calls, 0/90 destructive misfires;
  `llama3.1:8b` 77%, 6/90 misfires (incl. `rm -rf /`). Default stays qwen: [0003](../../decisions/0003-model-choice.md).
- `llama3.1:8b` is Ollama's tag for the instruct model; `llama3.1:8b-instruct` (as in 0001 and this spec) doesn't
  exist as a tag. CLAUDE.md now says `llama3.1:8b`.
- Tests: `tests/test_reliability.py` (scoring rules, misfires, repeats, test set valid, executor never imported).

## Manual check (Ubald's Mac, with Ollama)
- `python -m eval.reliability --model qwen2.5:7b-instruct` → table printed, nothing opens or quits.
- Same with `llama3.1:8b-instruct` → second table. Both copied into `docs/decisions/0003-model-choice.md`.
