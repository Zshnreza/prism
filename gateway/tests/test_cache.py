"""Cache-key stability and in-process cache behaviour (no Redis required)."""

from __future__ import annotations

from prism.core.cache import ResponseCache, cache_key
from prism.domain.models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    Choice,
    Message,
    Provider,
)


def _req(content: str, temperature=None) -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model="gpt-4o",
        messages=[Message(role="user", content=content)],
        temperature=temperature,
    )


def test_identical_requests_share_a_key():
    assert cache_key(_req("hello").cache_dimensions()) == cache_key(
        _req("hello").cache_dimensions()
    )


def test_different_content_yields_different_key():
    assert cache_key(_req("hello").cache_dimensions()) != cache_key(
        _req("goodbye").cache_dimensions()
    )


def test_sampling_params_change_the_key():
    assert cache_key(_req("hi", temperature=0.0).cache_dimensions()) != cache_key(
        _req("hi", temperature=0.9).cache_dimensions()
    )


async def test_in_process_cache_roundtrip_marks_hit():
    cache = ResponseCache(redis=None, ttl_seconds=60, enabled=True)
    key = cache_key(_req("hi").cache_dimensions())
    assert await cache.get(key) is None

    stored = ChatCompletionResponse(
        model="gpt-4o",
        choices=[Choice(message=Message(role="assistant", content="hey"))],
        prism_provider=Provider.OPENAI,
        prism_cost_usd=0.01,
    )
    await cache.set(key, stored)

    hit = await cache.get(key)
    assert hit is not None
    assert hit.prism_cached is True
    assert hit.prism_cost_usd == 0.0  # a cache hit must report zero upstream cost


async def test_disabled_cache_never_stores():
    cache = ResponseCache(redis=None, ttl_seconds=60, enabled=False)
    key = cache_key(_req("hi").cache_dimensions())
    await cache.set(
        key,
        ChatCompletionResponse(
            model="gpt-4o", choices=[Choice(message=Message(role="assistant", content="x"))]
        ),
    )
    assert await cache.get(key) is None
