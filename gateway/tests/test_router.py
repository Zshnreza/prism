"""Routing + fallback policy tests.

We drive the Router with hand-built providers so failure modes are deterministic:
a provider that always fails (retryable), one that fails un-retryably, and the
mock that always succeeds.
"""

from __future__ import annotations

import httpx
import pytest

from prism.core.router import AllProvidersFailedError, Router
from prism.domain.models import ChatCompletionRequest, Message, Provider
from prism.providers.base import BaseProvider, ProviderError
from prism.providers.registry import ProviderRegistry, UnknownModelError


def _req(model: str = "gpt-4o") -> ChatCompletionRequest:
    return ChatCompletionRequest(model=model, messages=[Message(role="user", content="hi")])


class FailingProvider(BaseProvider):
    def __init__(self, provider: Provider, *, retryable: bool):
        self.name = provider
        self.calls = 0
        self._retryable = retryable

    @property
    def configured(self) -> bool:
        return True

    async def chat(self, request, *, upstream_model):
        self.calls += 1
        raise ProviderError(
            "boom", status=500 if self._retryable else 400, retryable=self._retryable
        )


async def test_happy_path_uses_primary(router):
    resp = await router.complete(_req("gpt-4o"))
    assert resp.prism_provider == Provider.OPENAI
    assert resp.choices[0].message.content.startswith("[prism-mock:openai]")
    assert resp.usage.total_tokens > 0


async def test_cost_is_annotated(router):
    resp = await router.complete(_req("gpt-4o"))
    assert resp.prism_cost_usd > 0
    assert resp.prism_latency_ms >= 0


async def test_unknown_model_raises(router):
    with pytest.raises(UnknownModelError):
        await router.complete(_req("totally-made-up"))


async def test_fallback_engages_when_primary_fails(settings):
    async with httpx.AsyncClient() as client:
        registry = ProviderRegistry(settings, client=client, use_mock=True)
        # Replace OpenAI (the primary for gpt-4o) with a retryable-failing provider.
        failing = FailingProvider(Provider.OPENAI, retryable=True)
        registry._providers[Provider.OPENAI] = failing
        router = Router(registry, max_retries=1)

        resp = await router.complete(_req("gpt-4o"))
        # Primary tried (1 + 1 retry) then fell back to a healthy provider.
        assert failing.calls == 2
        assert resp.prism_provider in (Provider.ANTHROPIC, Provider.GEMINI)


async def test_non_retryable_error_skips_retries_then_falls_back(settings):
    async with httpx.AsyncClient() as client:
        registry = ProviderRegistry(settings, client=client, use_mock=True)
        failing = FailingProvider(Provider.OPENAI, retryable=False)
        registry._providers[Provider.OPENAI] = failing
        router = Router(registry, max_retries=3)

        resp = await router.complete(_req("gpt-4o"))
        assert failing.calls == 1  # non-retryable: tried once, no retries
        assert resp.prism_provider in (Provider.ANTHROPIC, Provider.GEMINI)


async def test_all_providers_failing_raises(settings):
    async with httpx.AsyncClient() as client:
        registry = ProviderRegistry(settings, client=client, use_mock=True)
        for p in (Provider.OPENAI, Provider.ANTHROPIC, Provider.GEMINI, Provider.OLLAMA):
            registry._providers[p] = FailingProvider(p, retryable=True)
        router = Router(registry, max_retries=0)

        with pytest.raises(AllProvidersFailedError) as exc:
            await router.complete(_req("gpt-4o"))
        assert exc.value.attempts  # every attempt recorded for observability


async def test_explicit_provider_prefix_routing(router):
    resp = await router.complete(_req("anthropic:claude-3-5-haiku-latest"))
    assert resp.prism_provider == Provider.ANTHROPIC


async def test_ollama_prefix_routing(router):
    resp = await router.complete(_req("ollama/llama3.1"))
    assert resp.prism_provider == Provider.OLLAMA
