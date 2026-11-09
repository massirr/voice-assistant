# 0001 — Ollama native tool calling, not LangChain ReAct

Status: accepted · 2026-11-09

## Context
In class (`agentic-dev`, 23 Oct) we built a LangChain ReAct agent on `phi3`, following
[Building AI agents with local small language models](https://machinelearningmastery.com/building-ai-agents-with-local-small-language-models/).
ReAct makes the model write `Thought / Action / Action Input` as text, which LangChain parses with regexes.
Small models often break that format, `phi3` fails at tool calling in Ollama, and the article's imports
(`create_react_agent`, `hub.pull`) are already broken on current LangChain (we had to use `langchain_classic`).
Our assistant runs real actions, so a misfire can delete the wrong file, not just give a wrong answer.

## Decision
- Call Ollama's `/api/chat` directly with a `tools` list (Ollama 0.3+), get structured JSON tool calls back.
- No LangChain for this project. The tool set is fixed, so LangChain adds fragility without much benefit.
- Default model `qwen2.5:7b-instruct`, compare with `llama3.1:8b-instruct` on our own commands (issue: reliability test).
- Claude or another cloud LLM stays an optional fallback for commands the local model mishandles.

## Consequences
- We write a small tool-call loop ourselves (part of the paper: how it works, why).
- The confirmation step for destructive tools is mandatory (CLAUDE.md hard rule 2).
