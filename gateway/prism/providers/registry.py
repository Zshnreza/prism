"""Provider registry + model-alias resolution.

The registry is the one place that knows which concrete providers exist and how a
public model name maps to an upstream target. Routing logic (retries, fallback)
lives in :mod:`prism.core.router`; this module only answers "who can serve X?".
"""

from __future__ import annotations

import httpx

from prism.config import Settings
from prism.domain.models import Provider, RouteDecision
from prism.providers.anthropic import AnthropicProvider
from prism.providers.base import BaseProvider
from prism.providers.gemini import GeminiProvider
from prism.providers.mock import MockProvider
from prism.providers.ollama import OllamaProvider
from prism.providers.openai import OpenAIProvider

# Public model name -> (provider, upstream model). A model may be exposed under a
# friendly alias while pointing at a specific upstream snapshot.
_MODEL_MAP: dict[str, tuple[Provider, str]] = {
    "gpt-4o": (Provider.OPENAI, "gpt-4o"),
    "gpt-4o-mini": (Provider.OPENAI, "gpt-4o-mini"),
    "gpt-4.1": (Provider.OPENAI, "gpt-4.1"),
    "gpt-4.1-mini": (Provider.OPENAI, "gpt-4.1-mini"),
    "o3-mini": (Provider.OPENAI, "o3-mini"),
    "claude-3-5-sonnet": (Provider.ANTHROPIC, "claude-3-5-sonnet-latest"),
    "claude-3-5-haiku": (Provider.ANTHROPIC, "claude-3-5-haiku-latest"),
    "claude-3-opus": (Provider.ANTHROPIC, "claude-3-opus-latest"),
    "gemini-1.5-pro": (Provider.GEMINI, "gemini-1.5-pro"),
    "gemini-1.5-flash": (Provider.GEMINI, "gemini-1.5-flash"),
}

# Sensible default fallback chains keyed by capability tier. When a primary
# fails, Prism tries the next comparable model from a *different* provider.
_FALLBACK_TIERS: dict[str, list[tuple[Provider, str]]] = {
    "frontier": [
        (Provider.OPENAI, "gpt-4o"),
        (Provider.ANTHROPIC, "claude-3-5-sonnet-latest"),
        (Provider.GEMINI, "gemini-1.5-pro"),
    ],
    "fast": [
        (Provider.OPENAI, "gpt-4o-mini"),
        (Provider.ANTHROPIC, "claude-3-5-haiku-latest"),
        (Provider.GEMINI, "gemini-1.5-flash"),
    ],
}

_MODEL_TIER: dict[str, str] = {
    "gpt-4o": "frontier",
    "gpt-4.1": "frontier",
    "claude-3-5-sonnet": "frontier",
    "claude-3-opus": "frontier",
    "gemini-1.5-pro": "frontier",
    "gpt-4o-mini": "fast",
    "gpt-4.1-mini": "fast",
    "o3-mini": "fast",
    "claude-3-5-haiku": "fast",
    "gemini-1.5-flash": "fast",
}


class UnknownModelError(Exception):
    pass


class ProviderRegistry:
    """Owns provider instances and resolves model aliases to routes."""

    def __init__(self, settings: Settings, *, client: httpx.AsyncClient, use_mock: bool = False):
        self._settings = settings
        self._use_mock = use_mock
        self._providers: dict[Provider, BaseProvider] = {}
        if use_mock:
            for p in Provider:
                self._providers[p] = MockProvider(provider=p)
        else:
            self._providers[Provider.OPENAI] = OpenAIProvider(
                client=client, api_key=settings.openai_api_key
            )
            self._providers[Provider.ANTHROPIC] = AnthropicProvider(
                client=client, api_key=settings.anthropic_api_key
            )
            self._providers[Provider.GEMINI] = GeminiProvider(
                client=client, api_key=settings.gemini_api_key
            )
            self._providers[Provider.OLLAMA] = OllamaProvider(
                client=client, base_url=settings.ollama_base_url
            )

    def get(self, provider: Provider) -> BaseProvider:
        return self._providers[provider]

    def is_configured(self, provider: Provider) -> bool:
        prov = self._providers.get(provider)
        return bool(prov and prov.configured)

    def resolve(self, model: str) -> RouteDecision:
        """Map a public model name to a primary route + fallback chain.

        ``ollama/<name>`` and ``<provider>:<model>`` explicit forms bypass the
        alias table so callers can address any upstream model directly.
        """
        provider, upstream = self._resolve_primary(model)

        fallbacks: list[tuple[Provider, str]] = []
        if self._settings.fallbacks_enabled:
            tier = _MODEL_TIER.get(model)
            for cand_provider, cand_model in _FALLBACK_TIERS.get(tier, []):
                if cand_provider == provider and cand_model == upstream:
                    continue  # don't fall back to the primary
                if self._use_mock or self.is_configured(cand_provider):
                    fallbacks.append((cand_provider, cand_model))

        return RouteDecision(provider=provider, upstream_model=upstream, fallbacks=fallbacks)

    def _resolve_primary(self, model: str) -> tuple[Provider, str]:
        if model.startswith("ollama/"):
            return (Provider.OLLAMA, model.split("/", 1)[1])
        if ":" in model and model.split(":", 1)[0] in Provider._value2member_map_:
            prov_str, upstream = model.split(":", 1)
            return (Provider(prov_str), upstream)
        if model in _MODEL_MAP:
            return _MODEL_MAP[model]
        raise UnknownModelError(
            f"Unknown model '{model}'. Use a known alias, 'provider:model', or 'ollama/model'."
        )

    @staticmethod
    def known_models() -> list[str]:
        return sorted(_MODEL_MAP)
