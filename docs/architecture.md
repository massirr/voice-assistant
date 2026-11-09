# Architecture

## Signal path
```
Microphone → Wake word (local, always on) → Speech-to-text (Whisper / OS native)
          → Brain: Ollama /api/chat with tools.json → picks tool + arguments
          → [destructive? → confirm] → Executor (macOS: osascript/open/zsh · Windows: PowerShell/AHK)
          → Action log → Text-to-speech (say / System.Speech)
```
Everything runs locally. A cloud LLM (Claude) is an optional fallback later, not the default.

## Who owns what
We split by **architectural boundary**, not by who is faster. We meet at one contract: `assistant/tools.json`.

| Area label | Owner | Covers |
|---|---|---|
| `area:voice` | Koze (to confirm) | mic capture, wake word (Porcupine), STT (Whisper) |
| `area:brain` | Koze (to confirm) | Ollama client, prompt, tool-call parsing, reliability tests |
| `area:executor-mac` | Koze (to confirm, on a Mac) | macOS implementations of every tool |
| `area:executor-windows` | Ubald (to confirm) | Windows implementations of every tool |
| `area:safety` | Ubald (to confirm) | confirmation step, action log |
| `area:output` | Ubald (to confirm) | TTS, later the app shell (Tauri/Electron) |
| `contract` | both | `assistant/tools.json` (both approve) |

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
