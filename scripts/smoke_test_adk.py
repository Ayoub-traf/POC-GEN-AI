"""Test de fumée : un agent ADK minimal qui appelle gpt-6-luna via LiteLLM."""
import asyncio
import os
import sys

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner

load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    sys.exit("Erreur : OPENAI_API_KEY manque dans .env (voir .env.example).")

model_name = os.getenv("OPENAI_MODEL", "gpt-6-luna")

agent = LlmAgent(
    name="smoke_agent",
    model=LiteLlm(model=f"openai/{model_name}", reasoning_effort="low"),
    instruction="Tu es un assistant SQL. Réponds brièvement.",
)


async def main():
    runner = InMemoryRunner(agent=agent)
    await runner.run_debug("Écris une requête SQL qui compte les lignes de la table orders.")


asyncio.run(main())