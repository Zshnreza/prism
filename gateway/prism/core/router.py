"""Request router: the orchestration heart of the gateway.

Given a normalised request it:
  1. resolves the model alias to a primary provider + fallback chain,
  2. tries the primary with bounded retries,
  3. fails over to comparable models on *retryable* errors,
  4. annotates the response with provider, latency and computed cost.

Caching, rate limiting and persistence are deliberately *not* here — they wrap
the router at the API layer. This keeps the routing policy a small, pure, and
heavily-tested unit.
"""

from __future__ import annotations

import time

from prism.domain.models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    Choice,
    Message,
    Provider,
)
from prism.domain.pricing import estimate_cost
from prism.logging import get_logger
from prism.providers.base import ProviderError
from prism.providers.registry import ProviderRegistry

log = get_logger("prism.router")


class AllProvidersFailedError(Exception):
    """Raised when the primary and every fallback have been exhausted."""

    def __init__(self, attempts: list[tuple[Provider, str, str]]):
        self.attempts = attempts
        detail = "; ".join(f"{p.value}:{m} -> {err}" for p, m, err in attempts)
        super().__init__(f"all providers failed: {detail}")


class Router:
    def __init__(self, registry: ProviderRegistry, *, max_retries: int = 2):
        self._registry = registry
        self._max_retries = max_retries

    async def complete(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        route = self._registry.resolve(request.model)
        targets: list[tuple[Provider, str]] = [(route.provider, route.upstream_model)]
        targets.extend(route.fallbacks)

        attempts: list[tuple[Provider, str, str]] = []
        started = time.perf_counter()

        for provider, upstream_model in targets:
            provider_impl = self._registry.get(provider)
            if not provider_impl.configured:
                attempts.append((provider, upstream_model, "not configured"))
                continue

            for attempt in range(self._max_retries + 1):
                try:
                    result = await provider_impl.chat(request, upstream_model=upstream_model)
                    latency_ms = int((time.perf_counter() - started) * 1000)
                    cost = estimate_cost(request.model, result.usage)
                    is_fallback = (provider, upstream_model) != (
                        route.provider,
                        route.upstream_model,
                    )
                    if is_fallback:
                        log.info(
                            "served via fallback",
                            extra={"requested": request.model, "served_by": provider.value},
                        )
                    return ChatCompletionResponse(
                        model=request.model,
                        choices=[
                            Choice(
                                message=Message(role="assistant", content=result.content),
                                finish_reason=result.finish_reason,
                            )
                        ],
                        usage=result.usage,
                        prism_provider=provider,
                        prism_cost_usd=cost,
                        prism_latency_ms=latency_ms,
                    )
                except ProviderError as exc:
                    attempts.append((provider, upstream_model, str(exc)))
                    if not exc.retryable:
                        break  # client error: don't retry this provider, try next target
                    if attempt < self._max_retries:
                        log.warning(
                            "retrying provider",
                            extra={"provider": provider.value, "attempt": attempt + 1},
                        )
                        continue
                    break  # exhausted retries for this provider; move to fallback

        raise AllProvidersFailedError(attempts)
