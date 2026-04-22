"""Browser-use demo against Azure OpenAI using Entra ID auth (no API keys).

Runs three small tasks to show off what the library can do:
  1. Structured extraction   - scrape Hacker News top 5 stories as JSON
  2. Multi-step navigation   - look up a weather forecast
  3. Search + summarization  - search GitHub and summarize a repo

Auth uses DefaultAzureCredential, which picks up (in order):
  - Managed Identity when running in Azure
  - Workload Identity (AKS)
  - Environment variables (AZURE_CLIENT_ID / SECRET / TENANT_ID)
  - `az login` on your workstation
  - VS Code / Azure PowerShell signed-in user

Prereqs:
  pip install -r requirements.txt
  playwright install chromium
  az login                     # for local dev
  # Ensure your identity has role `Cognitive Services OpenAI User`
  # on the target resource.
"""

from __future__ import annotations

import asyncio
import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from browser_use import Agent, ChatAzureOpenAI
from dotenv import load_dotenv

load_dotenv()

AZURE_ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"]
AZURE_DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]
AZURE_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


def build_llm() -> ChatAzureOpenAI:
    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(),
        COGNITIVE_SERVICES_SCOPE,
    )
    return ChatAzureOpenAI(
        model=AZURE_DEPLOYMENT,
        azure_endpoint=AZURE_ENDPOINT,
        api_version=AZURE_API_VERSION,
        azure_ad_token_provider=token_provider,
    )


async def run_task(label: str, task: str, llm: ChatAzureOpenAI) -> None:
    print(f"\n{'=' * 70}\n{label}\n{'=' * 70}")
    print(f"TASK: {task}\n")

    agent = Agent(task=task, llm=llm)
    history = await agent.run()

    print("\n--- FINAL RESULT ---")
    print(history.final_result() or "(no final result returned)")


async def main() -> None:
    llm = build_llm()

    await run_task(
        label="1. Structured extraction — Hacker News top 5",
        task=(
            "Go to https://news.ycombinator.com and extract the top 5 stories "
            "from the front page. For each story return rank, title, url, points, "
            "author, and comment count. Respond with ONLY a JSON array, no prose."
        ),
        llm=llm,
    )

    await run_task(
        label="2. Multi-step navigation — weather forecast",
        task=(
            "Go to https://forecast.weather.gov, search for ZIP code 10001, "
            "and report today's forecast high and low in Fahrenheit, plus a "
            "one-sentence summary of the conditions."
        ),
        llm=llm,
    )

    await run_task(
        label="3. Search + summarization — GitHub repo lookup",
        task=(
            "Go to https://github.com, search for 'browser-use browser-use', "
            "open the top repository, and report: the star count, the primary "
            "language, and a two-sentence plain-English summary of what the "
            "project does."
        ),
        llm=llm,
    )


if __name__ == "__main__":
    asyncio.run(main())
