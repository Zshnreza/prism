"""Response cache.

Exact-match caching keyed by a stable hash of the request's semantic dimensions
(model + messages + sampling params). Redis is used when reachable so the cache
is shared across gateway replicas; otherwise Prism transparently degrades to a
bounded in-process LRU so a single node still benefits and dev needs no Redis.

Semantic caching (embedding-similarity hits) is scaffolded behind a feature flag
and documented in ROADMAP; exact caching alone already eliminates the bulk of
duplicate spend in agentic and retrieval workloads.
"""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from typing import Any

from prism.domain.models import ChatCompletionResponse
from prism.logging import get_logger

log = get_logger("prism.cache")


def cache_key(dimensions: dict[str, Any]) -> str:
    """Deterministic key from request dimensions (order-independent)."""
    blob = json.dumps(dimensions, sort_keys=True, separators=(",", ":"), default=str)
    return "prism:cache:" + hashlib.sha256(blob.encode()).hexdigest()


class _LRU:
    """Tiny bounded LRU used as the in-process fallback backend."""

    def __init__(self, capacity: int = 2048):
        self._data: OrderedDict[str, str] = OrderedDict()
        self._cap = capacity

    def get(self, key: str) -> str | None:
        if key not in self._data:
            return None
        self._data.move_to_end(key)
        return self._data[key]

    def set(self, key: str, value: str) -> None:
        self._data[key] = value
        self._data.move_to_end(key)
        while len(self._data) > self._cap:
            self._data.popitem(last=False)


class ResponseCache:
    """Async response cache with a Redis primary and in-process fallback."""

    def __init__(self, *, redis: Any | None, ttl_seconds: int, enabled: bool = True):
        self._redis = redis
        self._ttl = ttl_seconds
        self._enabled = enabled
        self._local = _LRU()

    async def get(self, key: str) -> ChatCompletionResponse | None:
        if not self._enabled:
            return None
        raw: str | None = None
        if self._redis is not None:
            try:
                raw = await self._redis.get(key)
            except Exception as exc:  # noqa: BLE001 — cache must never fail a request
                log.warning("redis get failed, using local cache", extra={"error": str(exc)})
                raw = self._local.get(key)
        else:
            raw = self._local.get(key)

        if not raw:
            return None
        response = ChatCompletionResponse.model_validate_json(raw)
        response.prism_cached = True
        response.prism_cost_usd = 0.0  # a cache hit costs nothing upstream
        return response

    async def set(self, key: str, response: ChatCompletionResponse) -> None:
        if not self._enabled:
            return
        payload = response.model_dump_json()
        if self._redis is not None:
            try:
                await self._redis.set(key, payload, ex=self._ttl)
                return
            except Exception as exc:  # noqa: BLE001
                log.warning("redis set failed, using local cache", extra={"error": str(exc)})
        self._local.set(key, payload)
