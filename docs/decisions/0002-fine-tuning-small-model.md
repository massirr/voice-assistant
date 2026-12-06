# 0002 — Try one fine-tuning run (LoRA on a small model) next to prompting

Status: deferred · 2026-12-02 · not done this term (proposed 2026-11-11)

> **Deferred (Koze, 2026-12-02).** With one week left we finish voice (#11, #4, #12) and the reliability test (#8)
> first. #14–#16 are closed as not planned; this record stays as the plan for future work and goes into the paper's
> "future work" section. The #8 test set is the baseline a later run would be measured against.

## Context
- The course is about understanding how the technology works. So far the brain only uses prompting
  ([0001](0001-ollama-native-tool-calling.md)): a general model (`qwen2.5:7b-instruct`) picks a tool from
  `assistant/tools.json`. We have not fine-tuned anything yet and want to try it once, to understand it and to
  have a measured before/after for the paper.
- Our task is narrow: a small fixed tool set and short spoken commands. That is the kind of task where a small
  fine-tuned model can plausibly match a bigger untuned one. A smaller model is also faster, which matters for a
  voice assistant.
- A wrong tool choice is our main risk ([CLAUDE.md](../../CLAUDE.md) hard rule 2), so "does it misfire less?"
  is a better question than "does it feel smarter?".

## Decision
- Do **one** supervised fine-tuning run with LoRA (QLoRA if memory is tight) on a small instruct model (1.5–3B
  class). Hypothesis: it matches or beats the untuned 7B on our own commands, with lower latency.
- **Baseline = the untuned model from the reliability test (#8).** The same frozen test set is used for both and
  is never part of the training data. Control: also try the untuned model with few-shot examples in its prompt,
  so we can tell fine-tuning gains from plain prompt gains.
- **Data is generated from `tools.json`** (hand-written seeds plus variations; a larger model may help
  paraphrase). No real logs, no personal data. Using the action log (#2) and the user's confirm/deny decisions as
  extra data is an idea for later, not part of this run: real commands stay local and are never committed.
- **Tooling follows the machine:** Mac → `mlx-lm` (`mlx_lm.lora`); NVIDIA GPU → Unsloth/TRL; otherwise a free
  cloud GPU notebook with synthetic data only.
- **Delivery to the assistant: merge the adapter into the base model, convert to GGUF, `ollama create` with
  `FROM <file>.gguf`.** Not an `ADAPTER` line: current Ollama source rejects LoRA adapters. This is checked on
  our installed Ollama version in a dry run before any training (#15). `mlx_lm.fuse --export-gguf` only supports
  Llama, Mistral and Mixtral style models, so a Llama-family base avoids a detour through llama.cpp's converter.
- **Time-boxed and optional.** Demo 1 (#10) does not wait for it. If there is no working model by the date we
  agree in the spec of #15, we write up what we learned and keep prompting. A negative result is a valid result.

Work is split in three issues: dataset (#14), training and Ollama import (#15), before/after evaluation (#16).

## Consequences
- **`tools.json` is the training schema.** Changing it after the data is generated means regenerating the data and
  retraining. So #6 (lock v1) comes first, and a later contract PR must mention the retraining cost.
- Hard rule 2 is unchanged: a tuned model is still gated by confirmation. "Destructive misfire rate" is one of
  the numbers in #16.
- Hard rule 4 needs an addition: LoRA adapters are `.safetensors`, which `.gitignore`, `CLAUDE.md` and the
  `security-check` skill do not cover yet. Add `*.safetensors`, `adapters/` and `fused_model/` (part of #15; edits
  `CLAUDE.md`, so the other person approves).
- The paper gets an empirical section: what we trained, on what, and what changed.
- This is the riskiest part of the project (new tooling, hardware limits). That is why it is time-boxed.

## Open questions
- ~~Which machine trains~~ → **Ubald's Mac** (Apple M-series, likely M3, 32 GB unified memory), so tooling is
  `mlx-lm`. Koze's laptop never trains (rule 6). Cloud notebook only if a run is too slow. (Koze, 2026-11-11)
- Base model: pick after the hardware answer and after #8 shows which model family we use.
- ~~Owner~~ → Ubald builds and runs #14–#16, Koze writes the specs and reviews. Command language(s): English only or Dutch too (decided in #14).

## References
- mlx-lm LoRA: <https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md> (data format with `tool_calls`, fuse, GGUF limits)
- Ollama import: <https://github.com/ollama/ollama/blob/main/docs/import.mdx> and `server/create.go` (adapters rejected)
- Unsloth: <https://github.com/unslothai/unsloth/wiki/Home> (QLoRA with `SFTTrainer`, `save_pretrained_gguf`)
- Idea only, not a dependency: OpenJarvis picks training pairs from traces that succeeded and scored well
  (`src/openjarvis/learning/training/data.py` in <https://github.com/open-jarvis/OpenJarvis>).
