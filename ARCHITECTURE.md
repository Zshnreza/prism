# Architecture

Prism is deliberately small at its core and additive at its edges. This document
explains how the pieces fit so you can extend it confidently.

## Design principles

1. **Clean Architecture.** Dependencies point inward. The `domain` layer knows
   nothing about FastAPI, httpx, or SQLAlchemy. The `api` layer is a thin
   translation over `core` services.
2. **One normalised shape.** Every provider adapter converts its vendor's wire
   format into the same `ProviderResult`. Nothing downstream of an adapter knows
   or cares which vendor answered — that's what makes routing, caching, cost, and
   observability provider-agnostic.
3. **Graceful degradation.** Redis and Postgres are optional. If they're absent
   or unreachable, Prism falls back to in-process equivalents and keeps serving.
   Infrastructure hiccups must never fail a request that could otherwise succeed.
4. **Fail open on ancillary paths, fail loud on the hot path.** Cache, rate-limit,
   and logging failures degrade quietly (and are logged). A bad model name or a
   total provider outage returns a clear error.

## Layers

```
gateway/prism/
├── domain/          # entities + value objects (framework-free)
│   ├── models.py    # OpenAI-compatible request/response, Provider enum, Usage
│   └── pricing.py   # pricing tables + cost math (the trust anchor)
├── providers/       # one adapter per upstream, behind BaseProvider
│   ├── base.py      # the adapter contract + ProviderError
│   ├── openai.py    anthropic.py  gemini.py  ollama.py
│   ├── mock.py      # deterministic in-process provider (dev + tests)
│   └── registry.py  # model-alias resolution + fallback-chain construction
├── core/            # application services
│   ├── router.py    # route → retry → fallback → annotate (pure, heavily tested)
│   ├── cache.py     # exact-match cache (Redis primary, LRU fallback)
│   ├── ratelimit.py # distributed fixed-window limiter (fail-open)
│   └── keys.py      # virtual-key auth + minting
├── db/              # persistence (the observability substrate)
│   ├── models.py    # SQLAlchemy ORM: virtual_keys, request_logs
│   ├── repository.py# writes + analytics aggregations
│   └── base.py      # async engine/session factory (Postgres or SQLite)
├── api/             # FastAPI HTTP layer
│   ├── deps.py      # auth + rate-limit dependencies
│   └── v1/          # chat.py, admin.py, health.py (versioned)
├── config.py        # typed settings (pydantic-settings)
├── logging.py       # structured JSON logging + request-id context
├── middleware.py    # correlation id, access log, error shaping
└── main.py          # composition root (wires everything onto app.state)
```

## The request lifecycle

A `POST /v1/chat/completions` flows through composable stages, each a small
collaborator so the endpoint reads like the lifecycle it implements:

1. **Authenticate** (`api/deps.get_principal`) — resolve the `Bearer` token to a
   `Principal` via the master key or the virtual-key store.
2. **Rate limit** (`api/deps.enforce_rate_limit`) — fixed-window check per key.
3. **Cache lookup** (`core/cache`) — hash the request's semantic dimensions; a
   hit short-circuits everything and is recorded at zero cost.
4. **Route + complete** (`core/router`) — resolve the alias to a primary provider
   plus a fallback chain, try the primary with bounded retries, and fail over to
   comparable models on *retryable* errors.
5. **Annotate** — attach `prism_provider`, `prism_cost_usd`, `prism_latency_ms`.
6. **Cache store + ledger write** — persist the response and an immutable
   `request_logs` row (best-effort; a logging failure never breaks the response).

## Routing & fallback

`ProviderRegistry.resolve()` maps a public model name to a `RouteDecision`
(primary target + ordered fallbacks). Fallback chains are defined per capability
tier ("frontier", "fast") so a failed frontier model fails over to another
frontier-class model from a different vendor — never silently to a weaker one.

The `Router` distinguishes **retryable** errors (5xx, 429, transport) from
**non-retryable** ones (4xx). Retryable errors are retried on the same provider
up to `max_retries`, then the next target is tried. Non-retryable errors skip
straight to the next target. If every target is exhausted, the caller gets a
`502` with the full attempt trace for debugging.

## Caching

Keys are a SHA-256 of the request's semantic dimensions (model, messages,
sampling params) — order-independent and deterministic. Redis is the shared
backend across replicas; a bounded in-process LRU is the single-node fallback.
Exact-match caching alone removes the bulk of duplicate spend in agentic and
retrieval workloads. Semantic (embedding-similarity) caching is scaffolded behind
a flag and tracked for v1.1.

## Cost accounting

All prices live in one auditable table (`domain/pricing.py`), USD per 1M tokens,
overridable per-deployment via `pricing.override.json`. Cost is computed from
provider-reported token usage where available and a cheap estimate otherwise.
Unknown models cost `0` *and are flagged* (`is_priced`) so the gap is visible on
the dashboard rather than silently wrong.

## Scaling

The gateway is stateless — all shared state lives in Redis (cache, rate limits)
and Postgres (ledger). Scale horizontally by running more replicas behind a load
balancer; the fixed-window limiter and cache stay correct because they're backed
by Redis. The ledger is append-only and indexed for the dashboard's time-series
and group-by access patterns.

## Testing strategy

The deterministic `MockProvider` lets the *entire* stack — routing, fallback,
caching, cost, HTTP contract — run in-process with no network, no Docker, and no
API keys, so CI validates real behaviour on every commit in under a second.
Failure modes (retryable vs. non-retryable, total outage) are driven with
purpose-built failing providers in `tests/test_router.py`.
