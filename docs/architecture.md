# Architecture

## Signal path
```
Microphone → Wake word (local, always on) → Speech-to-text (Whisper / OS native)
          → Brain: Ollama /api/chat with tools.json → picks tool + arguments
          → [destructive? → confirm] → Executor (macOS: osascript/open/zsh · Windows: PowerShell/AHK)
          → Action log → Text-to-speech (say / System.Speech)
```
Everything runs locally. A cloud LLM (Claude) is an optional fallback later, not the default.

## Who does what
We split by **role and by machine**. Koze's laptop (8 GB) can't run local models, Ubald's (32 GB) can.

| Role | Who | Does |
|---|---|---|
| Spec + review + merge | Koze | writes every spec, reviews and merges every PR, runs macOS-only manual checks, paper (#13) |
| Build + run | Ubald | builds every issue, runs everything that loads a model (Ollama, Whisper, fine-tuning, reliability tests) |
| Contract | both | `assistant/tools.json` (both approve) |

The `area:*` labels still say *which part* of the pipeline an issue touches:
`voice` (mic, wake word, STT) · `brain` (Ollama client, prompt, reliability) · `executor-mac` · `executor-windows` ·
`safety` (confirm + log) · `output` (TTS, app shell).

## Module layout (grows with the issues, nothing built ahead)
```
assistant/
  tools.json        # the contract: Ollama tool schema + "destructive" flag
  brain.py          # Ollama client                      (area:brain)
  voice.py          # mic, wake word, STT                (area:voice)
  executors/mac.py, executors/windows.py                 (area:executor-*)
  safety.py         # confirm + log                      (area:safety)
  speak.py          # TTS                                (area:output)
```
`tools.json` entries are Ollama/OpenAI tool format plus one extra key, `destructive`. The brain strips it
before sending the list to Ollama; the safety layer reads it.

## Known limits
- Small local models misfire on tool choice/arguments more than Claude does → confirmation stays mandatory.
- macOS needs Microphone + Accessibility + Automation permissions; Windows may need elevation for some commands.
