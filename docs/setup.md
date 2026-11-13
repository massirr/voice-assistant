# Setup: Ubald's machine (the one that runs models)

Koze's laptop never runs models (rule 6 in `CLAUDE.md`). Everything below is for Ubald's Mac (32 GB).
Run it in **Terminal**, once. About 20 minutes, most of it downloading the models.

## 1. Install the tools
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"   # skip if `brew` exists
brew install git gh python@3.12
brew install --cask ollama
curl -fsSL https://claude.ai/install.sh | bash      # Claude Code (needs a Claude account)
```
Open the Ollama app once (Applications). It stays in the menu bar and runs in the background.

| Tool | Why we need it |
|---|---|
| Homebrew (`brew`) | installs the other tools |
| Git | keeps the code history, branches |
| GitHub CLI (`gh`) | issues, PRs and reviews from the terminal |
| Python 3.12 | the assistant is written in Python |
| Ollama | runs the local language model (the "brain") |
| Claude Code | runs our project skills: `/spec`, `reviewer`, `/spec-close`, `/security-check` |

## 2. Log in and get the code
```bash
gh auth login                       # GitHub.com → HTTPS → log in with a browser
git config --global user.name  "Ubald"
git config --global user.email "<your GitHub email>"
git config --global pull.rebase false   # `git pull` merges (our rule), no "divergent branches" warning
gh repo clone massirr/voice-assistant
cd voice-assistant
```

## 3. Python environment + tests
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest                              # expect: all passed
```

## 4. Models
```bash
ollama pull qwen2.5:7b-instruct     # default model, ~4.7 GB
ollama pull llama3.1:8b             # model to compare against, ~4.9 GB
ollama run qwen2.5:7b-instruct "Answer with one word: what colour is the sky?"
```
An answer within a few seconds means it works. Ollama listens on `http://localhost:11434`; that's the address our
code talks to. Check the chip too: Apple menu → About This Mac. Apple Silicon (M1–M4) matters for fine-tuning (#15).

## 5. Daily loop
```bash
git switch main && git pull
git switch feat/<issue>-<slug>      # the branch Koze pushed with the spec on it
claude                              # "build the spec in docs/specs/<n>-<slug>.md"
```
Then the `reviewer` agent, `/spec-close`, and the PR goes to Koze.

Done when: `gh auth status` says logged in, `pytest` passes, `ollama list` shows both models.
