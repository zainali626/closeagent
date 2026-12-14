"""Model gateway - ADR-001 Decision 3: every model call goes through here.

The agent never calls a model directly. This module is the single door:
it picks the provider and model, and logs tokens, estimated cost, and
latency for every call to data/gateway_log.jsonl.

Provider is configuration, not code (ADR-002):
- CLOSEAGENT_PROVIDER=openai (default, development stand-in)
    OPENAI_API_KEY
- CLOSEAGENT_PROVIDER=azure (production target)
    AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_CHAT_DEPLOYMENT
Swapping providers changes environment variables only - the agent,
tools, and evals are untouched. Databricks Model Serving is the
documented secondary provider behind this same function.
"""

import json
import os
import time
from pathlib import Path

MODEL = "gpt-4.1-mini"
PRICE_PER_1M_TOKENS = {"input": 0.40, "output": 1.60}  # USD, gpt-4.1-mini
LOG_PATH = Path("data/gateway_log.jsonl")


def _client_and_model():
    provider = os.environ.get("CLOSEAGENT_PROVIDER", "openai").lower()
    if provider == "azure":
        from openai import AzureOpenAI

        endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
        api_key = os.environ.get("AZURE_OPENAI_API_KEY")
        deployment = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", MODEL)
        if not endpoint or not api_key:
            raise RuntimeError(
                "CLOSEAGENT_PROVIDER=azure needs AZURE_OPENAI_ENDPOINT and "
                "AZURE_OPENAI_API_KEY set in the environment (platform "
                "vault in production). Never commit keys to this repo."
            )
        client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version="2024-10-21",
            timeout=60.0,
            max_retries=1,
        )
        return client, deployment, provider
    from openai import OpenAI

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Set it in your shell and re-run. "
            "Never commit the key or put it in a file in this repo."
        )
    return OpenAI(timeout=60.0, max_retries=1), MODEL, provider


def chat(messages: list[dict], tools: list[dict] | None = None):
    """One chat completion through the gateway. Returns the message."""
    client, model, provider = _client_and_model()
    kwargs = {"model": model, "messages": messages, "temperature": 0}
    if tools:
        kwargs["tools"] = tools
    start = time.time()
    response = client.chat.completions.create(**kwargs)
    latency_s = time.time() - start

    usage = response.usage
    cost_usd = (
        usage.prompt_tokens * PRICE_PER_1M_TOKENS["input"]
        + usage.completion_tokens * PRICE_PER_1M_TOKENS["output"]
    ) / 1_000_000
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as log:
        log.write(
            json.dumps(
                {
                    "provider": provider,
                    "model": model,
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "cost_usd": round(cost_usd, 6),
                    "latency_s": round(latency_s, 3),
                }
            )
            + "\n"
        )
    return response.choices[0].message
