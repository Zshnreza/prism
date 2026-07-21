"""Deterministic in-process provider used for tests and the zero-key demo.

When ``PRISM_ENVIRONMENT=development`` and no real provider keys are configured,
Prism falls back to this adapter so the whole stack — routing, caching, cost
accounting, dashboard — can be exercised end to end with no external calls and
no spend. It echoes a canned reply and reports plausible token usage.
"""

from __future__ import annotations

import asyncio

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult, Usage
from prism.providers.base import BaseProvider, estimate_tokens


class MockProvider(BaseProvider):
    name = Provider.OPENAI  # masquerades as the requested provider for accounting

    def __init__(self, *, provider: Provider = Provider.OPENAI, latency_ms: int = 25):
        # No HTTP client needed.
        self.name = provider
        self._latency = latency_ms / 1000

    @property
    def configured(self) -> bool:
        return True

    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        await asyncio.sleep(self._latency)
        last_user = next(
            (m.content for m in reversed(request.messages) if m.role == "user" and m.content),
            "",
        )
        reply = f"[prism-mock:{self.name.value}] echo — {last_user[:180]}"
        prompt_tokens = sum(estimate_tokens(m.content or "") for m in request.messages)
        completion_tokens = estimate_tokens(reply)
        return ProviderResult(
            content=reply,
            finish_reason="stop",
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
            raw_model=upstream_model,
        )
