"""Distributed rate limiting.

A fixed-window counter per API key per minute. Redis makes the limit correct
across replicas via an atomic ``INCR`` + ``EXPIRE``; without Redis we fall back
to an in-process window (correct for single-node deployments). The limiter never
throws — if the backend is unavailable it fails *open* so a Redis blip cannot
take down the gateway, and logs the degradation for alerting.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from prism.logging import get_logger

log = get_logger("prism.ratelimit")


@dataclass
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int


class RateLimiter:
    def __init__(self, *, redis: Any | None, default_rpm: int, enabled: bool = True):
        self._redis = redis
        self._default_rpm = default_rpm
        self._enabled = enabled
        self._local: dict[str, tuple[int, int]] = {}  # key -> (window_start, count)

    async def check(self, identity: str, *, rpm: int | None = None) -> RateLimitResult:
        limit = rpm or self._default_rpm
        if not self._enabled:
            return RateLimitResult(True, limit, limit, 0)

        window = int(time.time() // 60)
        reset = 60 - int(time.time() % 60)

        if self._redis is not None:
            try:
                redis_key = f"prism:rl:{identity}:{window}"
                count = await self._redis.incr(redis_key)
                if count == 1:
                    await self._redis.expire(redis_key, 60)
                allowed = count <= limit
                return RateLimitResult(allowed, limit, max(0, limit - count), reset)
            except Exception as exc:  # noqa: BLE001 — fail open
                log.warning("redis rate-limit failed, failing open", extra={"error": str(exc)})
                return RateLimitResult(True, limit, limit, reset)

        # In-process fallback.
        start, count = self._local.get(identity, (window, 0))
        if start != window:
            start, count = window, 0
        count += 1
        self._local[identity] = (start, count)
        return RateLimitResult(count <= limit, limit, max(0, limit - count), reset)
