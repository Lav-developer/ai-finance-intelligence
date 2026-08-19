"""
Provider-agnostic LLM abstraction.

The application does not depend on a specific vendor; when no provider is
configured (``LLM_PROVIDER`` is ``none``) the assistant still works using
``StructuredQueryEngine`` and a deterministic templated explainer. When a
provider is configured, the assistant augments responses with a natural
language explanation.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings

logger = logging.getLogger("afi.ai")


class LLMResponse:
    def __init__(self, text: str, provider: str, model: str | None = None):
        self.text = text
        self.provider = provider
        self.model = model


class LLMProvider:
    """Base class for providers."""

    name = "base"

    def complete(self, *, system: str, user: str, max_tokens: int = 400) -> LLMResponse:
        raise NotImplementedError


class NoOpProvider(LLMProvider):
    name = "none"

    def complete(self, *, system: str, user: str, max_tokens: int = 400) -> LLMResponse:
        return LLMResponse("", self.name)


class MockProvider(LLMProvider):
    """A mock provider useful for development without API access."""

    name = "mock"

    def complete(self, *, system: str, user: str, max_tokens: int = 400) -> LLMResponse:
        text = (
            "[mock LLM] I cannot call an external service, so the assistant has produced a "
            "structured, data-grounded answer below. Configure `LLM_PROVIDER` + `LLM_API_KEY` "
            "to enable richer natural-language explanations."
        )
        return LLMResponse(text, self.name)


class OpenAICompatibleProvider(LLMProvider):
    """
    OpenAI-compatible provider (works with OpenAI, OpenRouter, Together, etc.).

    Reads base URL from ``LLM_BASE_URL`` env var when set; defaults to
    OpenAI's public endpoint.
    """
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini", base_url: Optional[str] = None):
        if not api_key:
            raise ValueError("LLM_API_KEY required.")
        self.api_key = api_key
        self.model = model or settings.LLM_MODEL or "gpt-4o-mini"
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")

    def complete(self, *, system: str, user: str, max_tokens: int = 400) -> LLMResponse:
        try:
            with httpx.Client(timeout=20) as client:
                resp = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user},
                        ],
                        "max_tokens": max_tokens,
                        "temperature": 0.2,
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return LLMResponse(content, self.name, self.model)
        except Exception as e:
            logger.warning(f"LLM call failed: {e}")
            return LLMResponse("", self.name, self.model)


def get_provider() -> LLMProvider:
    """Factory: pick the right provider based on env settings."""
    name = (settings.LLM_PROVIDER or "none").lower().strip()
    if name == "mock":
        return MockProvider()
    if name in ("openai", "anthropic", "openrouter", "together"):
        return OpenAICompatibleProvider(api_key=settings.LLM_API_KEY, model=settings.LLM_MODEL)
    return NoOpProvider()
