"""Rate limiter behaviour with the in-process backend."""

from __future__ import annotations

from prism.core.ratelimit import RateLimiter


async def test_allows_up_to_limit_then_blocks():
    limiter = RateLimiter(redis=None, default_rpm=3, enabled=True)
    results = [await limiter.check("key-a") for _ in range(4)]
    assert [r.allowed for r in results] == [True, True, True, False]
    assert results[-1].remaining == 0


async def test_limits_are_isolated_per_identity():
    limiter = RateLimiter(redis=None, default_rpm=1, enabled=True)
    assert (await limiter.check("alice")).allowed is True
    assert (await limiter.check("bob")).allowed is True  # different key, own budget


async def test_disabled_limiter_always_allows():
    limiter = RateLimiter(redis=None, default_rpm=1, enabled=False)
    for _ in range(10):
        assert (await limiter.check("k")).allowed is True


async def test_per_key_override_beats_default():
    limiter = RateLimiter(redis=None, default_rpm=1, enabled=True)
    # An override of 5 lets the same identity through more times than the default.
    allowed = [(await limiter.check("vip", rpm=5)).allowed for _ in range(5)]
    assert all(allowed)
