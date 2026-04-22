# Browser-Use + Azure OpenAI (Entra ID) Demo

A minimal Python sample that drives a real browser with [browser-use](https://github.com/browser-use/browser-use), powered by an Azure OpenAI GPT-5.1 deployment using **Entra ID authentication** (no API keys).

The demo runs three tasks that exercise different browser-use capabilities:

1. **Structured extraction** — scrapes the top 5 stories from Hacker News and returns them as JSON.
2. **Multi-step navigation** — looks up a weather forecast by ZIP code on weather.gov.
3. **Search + summarization** — finds the browser-use repo on GitHub and describes what it does.

## Why Entra ID (and not an API key)?

Many enterprise Azure tenants disable local (key-based) auth on Cognitive Services resources. This sample uses `DefaultAzureCredential` from `azure-identity`, which works with:

- Managed Identity (when running in Azure VMs, App Service, Container Apps, Functions, AKS)
- Workload Identity federation
- Service Principal via environment variables (`AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`)
- Your local `az login` session
- VS Code / Azure PowerShell signed-in user

Same code runs locally and in production — only the surrounding identity changes.

## How the pieces fit together

```
┌─────────────────────────────────┐
│  demo.py (your code)            │
├─────────────────────────────────┤
│  browser-use 0.12+              │  Agent loop, LLM calls, task planning
├─────────────────────────────────┤
│  cdp-use                        │  Chrome DevTools Protocol client
├─────────────────────────────────┤
│  Chrome / Edge / Chromium       │  An existing browser on your machine
└─────────────────────────────────┘
```

- `pip install browser-use` pulls in all the Python libraries needed, including `cdp-use`.
- Browser-use 0.12+ talks to an **already-installed** Chrome, Edge, or Chromium over the Chrome DevTools Protocol. No extra browser download is needed — most Windows machines already have Edge and/or Chrome installed.
- When you run the demo, a real browser window opens and gets driven like a human is using it.

> **Note:** older tutorials for browser-use tell you to run `playwright install chromium`. That step is **not required** for version 0.12 and later — the library switched from Playwright to direct CDP control. You can safely skip it.

## Prerequisites

- **Python 3.11 or newer**
- An Azure subscription with a deployed GPT-5.x or GPT-4.x chat-completions-capable model
- The Azure CLI (`az`) installed and signed in for local development
- **Google Chrome, Microsoft Edge, or Chromium** installed on the machine (on Windows, Edge is pre-installed)
- Internet access at runtime — the agent fetches live web pages

## Required Azure role

Your identity needs data-plane access to the Cognitive Services / Azure OpenAI resource. Any **one** of these on the resource (or any parent scope that inherits to it) is enough:

- `Cognitive Services OpenAI User` — minimum, inference only (recommended for production workloads)
- `Cognitive Services User` — broader
- `Contributor` or `Owner` — works for dev; too broad for production

If you are Owner or Contributor at the **subscription** or **resource-group** scope that contains the resource, the permission is inherited and you do not need to grant anything extra.

To grant the minimal role explicitly:

```bash
az role assignment create \
  --role "Cognitive Services OpenAI User" \
  --assignee $(az ad signed-in-user show --query id -o tsv) \
  --scope $(az cognitiveservices account show \
              -g <resource-group> \
              -n <account-name> \
              --query id -o tsv)
```

## First-time setup

### ⚠ Use a virtual environment — this is not optional

`browser-use` pins very recent versions of several popular packages (`openai ≥ 2`, `pydantic ≥ 2.12`, `starlette 1.x`, `aiohttp 3.13+`, `pillow 12+`, and others). If you install it into your **system / base Python** — the one used by every other project on your machine — it will upgrade those shared dependencies and **break other Python apps you have installed**, such as `chainlit`, `langchain`, `langchain-openai`, `fastapi`, `semantic-kernel`, and anything else pinned to older versions.

A Python virtual environment (`.venv`) is an isolated copy of Python and its packages that lives inside this project folder. Installing into it affects only this project — nothing else on your machine sees those versions. This is the normal, expected workflow for any Python project and it takes about ten seconds to set up.

**The consequence of skipping the venv:** `pip install -r requirements.txt` still appears to succeed, but you will see a wall of red `ERROR: pip's dependency resolver does not currently take into account...` messages warning you that existing packages conflict with what was just installed. Other tools you rely on may stop working until you reinstall them.

### Setup steps

Pick the block that matches your shell. Every block starts by creating the venv and **verifying you're inside it** before installing anything.

### Windows — Command Prompt (`cmd.exe`)

```cmd
cd C:\Users\<you>\source\repos\Browser-Use-Testing

REM 1. Create the virtual environment (creates a .venv folder)
python -m venv .venv

REM 2. Activate it — your prompt should change to start with (.venv)
.venv\Scripts\activate

REM 3. VERIFY you are in the venv before installing anything
where python
REM  Expected output:
REM    C:\Users\<you>\source\repos\Browser-Use-Testing\.venv\Scripts\python.exe
REM  If it shows a different path (e.g. C:\Python312\python.exe), STOP — the
REM  venv is not active. Re-run .venv\Scripts\activate.

REM 4. Install Python dependencies into the venv
pip install -r requirements.txt

REM 5. Create your .env from the template
copy .env.example .env

REM 6. Sign in so DefaultAzureCredential can get a token
az login
```

### Windows — PowerShell

```powershell
cd C:\Users\<you>\source\repos\Browser-Use-Testing

# 1. Create the virtual environment
python -m venv .venv

# 2. Activate it (if blocked: Set-ExecutionPolicy -Scope Process RemoteSigned)
.venv\Scripts\Activate.ps1

# 3. Verify you are in the venv before installing
Get-Command python | Select-Object -ExpandProperty Source
# Expected: ...\Browser-Use-Testing\.venv\Scripts\python.exe

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create your .env from the template
Copy-Item .env.example .env

# 6. Sign in
az login
```

### macOS / Linux / WSL

```bash
cd ~/source/repos/Browser-Use-Testing

# 1. Create the virtual environment
python -m venv .venv

# 2. Activate it
source .venv/bin/activate

# 3. Verify you are in the venv before installing
which python
# Expected: .../Browser-Use-Testing/.venv/bin/python

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create your .env from the template
cp .env.example .env

# 6. Sign in
az login
```

You should see `(.venv)` at the start of your prompt once the virtual environment is active. That confirms subsequent `pip` and `python` commands use the isolated environment rather than the system Python.

### What if I already installed into the base Python by mistake?

If you ran `pip install -r requirements.txt` without activating a venv first and saw a block of `ERROR: pip's dependency resolver...` messages, fix it like this:

```cmd
REM Make sure no venv is active (prompt should NOT start with (.venv))
deactivate

REM Remove what browser-use pulled into the base Python
pip uninstall -y browser-use browser-use-sdk bubus cdp-use

REM If other apps (chainlit, langchain, semantic-kernel, etc.) are now broken,
REM reinstall them to restore their pinned versions.

REM Then follow the "Setup steps" section above — this time creating and
REM activating the .venv BEFORE running pip install.
```

## Configuration

Edit `.env` to match your deployment:

| Variable | Description | Example |
|---|---|---|
| `AZURE_OPENAI_ENDPOINT` | Full endpoint URL of your Azure OpenAI resource | `https://my-aoai.openai.azure.com/` |
| `AZURE_OPENAI_DEPLOYMENT` | The **deployment name** (not the model name) | `gpt-5.1` |
| `AZURE_OPENAI_API_VERSION` | Azure OpenAI REST API version | `2024-12-01-preview` |

Notes:

- The deployment *name* is whatever you picked when you deployed the model in Azure AI Foundry and may differ from the underlying model name.
- If your endpoint URL ends in `/openai/v1` (the new Azure OpenAI v1 API path), use only the base portion (`https://<resource>.openai.azure.com/`) for `AZURE_OPENAI_ENDPOINT`. The Python SDK adds the path itself.
- If you switch to a Codex variant (`gpt-5.1-codex`, `gpt-5.1-codex-mini`, `gpt-5.1-codex-max`), bump `AZURE_OPENAI_API_VERSION` to `2025-03-01-preview` or newer — those models require the Responses API, which browser-use auto-detects.

## Run the demo

### First run (after completing setup above)

```bash
python demo.py
```

A real browser window opens. The agent will read pages, click links, type into forms, and print results to your terminal between the three tasks.

Each task typically takes 30–90 seconds. Expect the full run to take 2–4 minutes.

### Subsequent runs

The virtual environment and `.env` already exist — you only need to reactivate the venv.

**Windows (Command Prompt):**
```cmd
cd C:\Users\<you>\source\repos\Browser-Use-Testing
.venv\Scripts\activate
python demo.py
```

**Windows (PowerShell):**
```powershell
cd C:\Users\<you>\source\repos\Browser-Use-Testing
.venv\Scripts\Activate.ps1
python demo.py
```

**macOS / Linux / WSL:**
```bash
cd ~/source/repos/Browser-Use-Testing
source .venv/bin/activate
python demo.py
```

If you closed and reopened your terminal since `az login`, the credential should still be cached — `DefaultAzureCredential` will pick it up automatically. If not, run `az login` again.

### Example output

Here is what the first few seconds of a successful run look like:

![Demo running in a terminal: Azure Entra ID token acquired from AzureCliCredential, browser-use 0.12.6 starting against provider=azure model=gpt-5.1, then the agent navigating to Hacker News and planning its extraction step.](images/Automation-Example.jpg)

A few things worth noticing in the output above:

- `azure.identity._credentials.chained] DefaultAzureCredential acquired a token from AzureCliCredential` — confirms Entra ID auth worked. No API key was used.
- `Starting a browser-use agent with version 0.12.6, with provider=azure and model=gpt-5.1` — the sample is hitting your GPT-5.1 deployment on Azure OpenAI.
- `Downloading uBlock Origin Lite extension... / Extracting ... / Cookie extension ... pre-populated` — browser-use auto-installs a few quality-of-life Chromium extensions the first time it runs (ad blocker, cookie-banner dismisser, background-tab keep-alive) to make scraping more reliable.
- `Eval: Navigation to the Hacker News front page succeeded ...` and `Next goal: Use the extract tool ...` — these are the agent's own reasoning steps. Each iteration prints an evaluation of the last action, a memory snapshot, and the next goal, so you can watch the agent think.

After each task completes, the script prints a `--- FINAL RESULT ---` block with the agent's answer (the JSON array of Hacker News stories, the weather forecast, or the GitHub repo summary, depending on the task).

## Project layout

```
Browser-Use-Testing/
├── .env.example              Environment template (endpoint, deployment, API version)
├── .gitignore                Keeps .venv, .env, caches, and runtime artifacts out of git
├── demo.py                   The sample: builds the LLM, runs 3 browser tasks
├── images/
│   └── Automation-Example.jpg   Screenshot used in this README
├── requirements.txt          Python dependencies
└── README.md                 This file
```

### What each part of `demo.py` does

- `build_llm()` — constructs a `ChatAzureOpenAI` with `DefaultAzureCredential` wrapped by `get_bearer_token_provider`. The provider is a callable that returns a fresh Entra ID token each time the SDK needs one. No API key is ever read or stored.
- `run_task(label, task, llm)` — wraps a natural-language task into a browser-use `Agent`, runs it, and prints the final result.
- `main()` — runs three example tasks back-to-back on a shared LLM instance.

## Customization

**Change the model:** edit `AZURE_OPENAI_DEPLOYMENT` in `.env`. The deployment must support chat completions and (for best results) vision.

**Add your own task:** call `run_task()` in `main()` with any natural-language description:

```python
await run_task(
    label="Custom task",
    task="Go to https://example.com and tell me the page title.",
    llm=llm,
)
```

**Run headless or pick a specific browser:** browser-use exposes its CDP/browser options through the `Agent` constructor. See the [browser-use docs](https://docs.browser-use.com/) for the full surface (headless mode, custom Chrome executable path, user-data-dir, etc.).

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'browser_use'` | Virtual environment not active, or dependencies not installed | Activate the venv (`.venv\Scripts\activate` or `source .venv/bin/activate`), then `pip install -r requirements.txt` |
| `ERROR: pip's dependency resolver does not currently take into account...` (chainlit, langchain, fastapi, semantic-kernel conflicts) | You installed into the system / base Python instead of a venv. browser-use upgraded shared packages that other apps depend on. | See **"What if I already installed into the base Python by mistake?"** above. Uninstall, then redo setup with the venv activated. |
| `'playwright' is not recognized as an internal or external command` | You followed an older tutorial. Browser-use 0.12+ does not use or install Playwright. | Skip the `playwright install chromium` step entirely. See the note in **"How the pieces fit together"**. |
| `DefaultAzureCredential failed to retrieve a token` | Not signed in locally | Run `az login` |
| `401 Unauthorized` / `PermissionDenied` | Identity lacks RBAC on the resource | Assign `Cognitive Services OpenAI User` (see above) |
| `ResourceNotFound` on the deployment | Wrong deployment name in `.env` | Verify with `az cognitiveservices account deployment list -g <rg> -n <account>` |
| Browser does not launch / "could not find a Chrome/Chromium install" | No compatible browser binary on the machine | Install Google Chrome or Microsoft Edge (on Windows, Edge is usually pre-installed) |
| PowerShell: "cannot be loaded because running scripts is disabled" when activating venv | Execution policy blocks script activation | `Set-ExecutionPolicy -Scope Process RemoteSigned`, then reactivate |
| Hangs or gets stuck in a loop | Task description too ambiguous | Tighten the wording; tell the agent what "done" looks like |
| `BadRequest` on a Codex variant | API version too old | Set `AZURE_OPENAI_API_VERSION=2025-03-01-preview` |
| `az: command not found` / not recognized | Azure CLI not installed or not on PATH | Install from <https://learn.microsoft.com/cli/azure/install-azure-cli> |

## How the auth flow actually works

1. `DefaultAzureCredential()` walks an ordered chain of credential sources and returns the first one that yields a valid token for `https://cognitiveservices.azure.com/.default`.
2. `get_bearer_token_provider(credential, scope)` returns a **callable**, not a token. Every time the OpenAI SDK needs to authenticate a request, it invokes the callable, which transparently refreshes the token when it's about to expire.
3. `ChatAzureOpenAI(..., azure_ad_token_provider=provider)` wires that callable into the underlying `AsyncAzureOpenAI` client.
4. Browser-use uses that client for all model calls; keys and tokens never live in your code or environment file.

## References

- [browser-use on GitHub](https://github.com/browser-use/browser-use)
- [browser-use supported models](https://docs.browser-use.com/customize/supported-models)
- [Azure Identity client library for Python](https://learn.microsoft.com/python/api/overview/azure/identity-readme)
- [Azure OpenAI managed identity authentication](https://learn.microsoft.com/azure/ai-services/openai/how-to/managed-identity)
