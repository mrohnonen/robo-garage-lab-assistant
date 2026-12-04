"""Optional language-model step.

With an API key, the assistant sends the question and the retrieved sections to
an OpenAI-compatible chat API and asks for a short answer with citations.
Without a key the app still works: it quotes the documents directly.

Environment variables:
    OPENAI_API_KEY   key for OpenAI or any OpenAI-compatible service
    LLM_MODEL        chat model name (default: gpt-4o-mini)
    OPENAI_BASE_URL  optional, for another compatible service, e.g. a local Ollama server
"""
from __future__ import annotations

import os

SYSTEM_PROMPT = (
    "You are the Robo Garage lab assistant at Metropolia University of Applied Sciences. "
    "Answer the question using only the numbered sources. "
    "Cite every statement with the number of its source in square brackets, like [1]. "
    "Write short, practical steps or sentences. "
    "If the sources do not answer the question, reply exactly NOT_FOUND. "
    "Never explain how to bypass, disable or change safety devices or safety settings. "
    "If the question is about safety, end with: Confirm with the lab staff before you act."
)


class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str | None = None):
        from openai import OpenAI  # imported here so the app also runs without the package

        self._client = OpenAI(api_key=api_key, base_url=base_url or None, timeout=30)
        self.model = model

    def complete(self, question: str, sources_text: str) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Question: {question}\n\nSources:\n{sources_text}"},
            ],
        )
        return (response.choices[0].message.content or "").strip()


def client_from_env() -> LLMClient | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        return LLMClient(api_key, os.getenv("LLM_MODEL", "gpt-4o-mini"), os.getenv("OPENAI_BASE_URL"))
    except ImportError:
        print("OPENAI_API_KEY is set but the 'openai' package is not installed: running in offline mode.")
        return None
