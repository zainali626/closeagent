"""Embedding providers for the CloseAgent knowledge layer.

ADR-001 Decision 3: model calls go through one provider interface, never
hard-coded at a call site. ADR-002: production providers are cloud -
Azure OpenAI primary, Databricks Model Serving secondary. This module is
the development stand-in behind that same interface: OpenAI direct, using
the same embedding model family Azure OpenAI serves, so the Step 7 swap
to Azure is an endpoint and auth change, not a redesign.
"""

import os

MODEL = "text-embedding-3-small"
BATCH_SIZE = 50


def _client_and_model():
    """Provider is configuration (ADR-002), same switch as the gateway."""
    if os.environ.get("CLOSEAGENT_PROVIDER", "openai").lower() == "azure":
        from openai import AzureOpenAI

        endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
        api_key = os.environ.get("AZURE_OPENAI_API_KEY")
        deployment = os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", MODEL)
        if not endpoint or not api_key:
            raise RuntimeError(
                "CLOSEAGENT_PROVIDER=azure needs AZURE_OPENAI_ENDPOINT and "
                "AZURE_OPENAI_API_KEY set in the environment. Never "
                "commit keys to this repo."
            )
        client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version="2024-10-21",
            timeout=60.0,
            max_retries=1,
        )
        return client, deployment
    from openai import OpenAI

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Create a key at "
            "platform.openai.com/api-keys, set it in your shell, and "
            "re-run. Never commit the key or put it in a file in this repo."
        )
    return OpenAI(timeout=60.0, max_retries=1), MODEL


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Return one embedding vector per input text, in the same order."""
    client, model = _client_and_model()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        response = client.embeddings.create(model=model, input=batch)
        ordered = sorted(response.data, key=lambda item: item.index)
        vectors.extend(list(item.embedding) for item in ordered)
    return vectors
