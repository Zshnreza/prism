"""Provider adapter contract.

Every upstream (OpenAI, Anthropic, Gemini, Ollama, …) implements
:class:`BaseProvider`. The rest of Prism only ever sees the normalised
:class:`~prism.domain.models.ProviderResult`, so adding a provider is a strictly
additive change — the routing, caching, cost and observability layers never need
to know which vendor answered.
"""

from __future__ import annotations

import abc

import httpx

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult


class ProviderError(Exception):
    """Raised when an upstream provider fails in a way worth failing over from."""

    def __init__(self, message: str, *, status: int | None = None, retryable: bool = True):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


def estimate_tokens(text: str) -> int:
    """Cheap, dependency-free token estimate (~4 chars/token).

    Used only when an upstream omits a usage block (some local models do). Real
    provider-reported usage is always preferred when present.
    """
    return max(1, len(text) // 4)


class BaseProvider(abc.ABC):
    """Abstract async chat provider."""

    name: Provider

    def __init__(self, *, client: httpx.AsyncClient, api_key: str = "", base_url: str = ""):
        self._client = client
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    @property
    def configured(self) -> bool:
        """Whether this provider has the credentials it needs to serve traffic."""
        return bool(self._api_key)

    @abc.abstractmethod
    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        """Execute a (non-streaming) chat completion against the upstream."""
        raise NotImplementedError
