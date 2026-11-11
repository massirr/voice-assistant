# Setup: Ubald's machine (the one that runs models)

Koze's laptop never runs models (rule 6 in `CLAUDE.md`). Everything below is for Ubald's Windows laptop (32 GB).
Run it in **PowerShell**, once. About 20 minutes, most of it downloading the models.

## 1. Install the tools
```powershell
winget install --id Git.Git -e
winget install --id GitHub.cli -e
winget install --id Python.Python.3.12 -e
winget install --id Ollama.Ollama -e
irm https://claude.ai/install.ps1 | iex      # Claude Code (needs a Claude account)
```
Close and reopen PowerShell so the new commands are found.

| Tool | Why we need it |
|---|---|
| Git | keeps the code history, branches |
| GitHub CLI (`gh`) | issues, PRs and reviews from the terminal |
| Python 3.12 | the assistant is written in Python |
| Ollama | runs the local language model (the "brain") |
| Claude Code | runs our project skills: `/spec`, `reviewer`, `/spec-close`, `/security-check` |

## 2. Log in and get the code
```powershell
gh auth login                       # GitHub.com → HTTPS → log in with a browser
git config --global user.name  "Ubald"
git config --global user.email "<your GitHub email>"
gh repo clone massirr/voice-assistant
cd voice-assistant
```

## 3. Python environment + tests
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
pytest                              # expect: all passed
```

## 4. Models
```powershell
ollama pull qwen2.5:7b-instruct     # default model, ~4.7 GB
ollama pull llama3.1:8b             # model to compare against, ~4.9 GB
ollama run qwen2.5:7b-instruct "Answer with one word: what colour is the sky?"
```
An answer within a few seconds means it works. Ollama keeps running in the background (tray icon) and listens on
`http://localhost:11434`. That's the address our code talks to.

## 5. Daily loop
```powershell
git switch main; git pull
git switch feat/<issue>-<slug>      # the branch Koze pushed with the spec on it
claude                              # "build the spec in docs/specs/<n>-<slug>.md"
```
Then the `reviewer` agent, `/spec-close`, and the PR goes to Koze.

Done when: `gh auth status` says logged in, `pytest` passes, `ollama list` shows both models.
