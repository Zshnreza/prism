# API Reference

Prism exposes an OpenAI-compatible chat endpoint plus admin/analytics and ops
routes. Interactive OpenAPI docs are at `/docs` (Swagger UI) and `/redoc` when
the gateway is running.

## Authentication

All `/v1/*` routes (except `/v1/models`) require a `Bearer` token:

```
Authorization: Bearer <sk-prism-... | master key>
```

- **Master key** (`PRISM_MASTER_KEY`) authenticates everything, including admin
  routes. Use it to mint virtual keys — not for application traffic.
- **Virtual keys** (`sk-prism-…`) authenticate chat traffic and carry their own
  optional rate limit and budget.

---

## `POST /v1/chat/completions`

OpenAI-compatible chat completion. Request body:

| Field | Type | Notes |
|---|---|---|
| `model` | string | Alias (`gpt-4o`), `provider:model`, or `ollama/model` |
| `messages` | array | `{role, content}` — `system`/`user`/`assistant`/`tool` |
| `temperature`, `top_p`, `max_tokens`, `stop` | — | Passed through to the provider |
| `stream` | bool | `false` supported; `true` returns `501` until v1.1 |
| `user` | string | Optional end-user identifier |
| `metadata` | object | Prism extension; ignored by upstreams |

**Response** is the standard OpenAI object plus Prism annotations:
`prism_provider`, `prism_cached`, `prism_cost_usd`, `prism_latency_ms`.

**Errors:** `400` unknown model · `401` bad key · `429` rate limited (with
`Retry-After`) · `501` streaming · `502` all providers failed (with attempt trace).

Example:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer sk-prism-..." \
  -H "Content-Type: application/json" \
  -d '{"model":"claude-3-5-sonnet","messages":[{"role":"user","content":"hi"}]}'
```

---

## `GET /v1/models`

Public model catalogue in OpenAI `/models` shape. No auth.

## `POST /v1/keys` (master only)

Mint a virtual key. The plaintext key is returned **once**.

```bash
curl -X POST http://localhost:8000/v1/keys \
  -H "Authorization: Bearer $PRISM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"project":"search-team","rpm":120,"monthly_budget_usd":500}'
# -> {"key_id":"key_...","api_key":"sk-prism-...","project":"search-team"}
```

## `GET /v1/analytics/summary?hours=24[&project=...]` (master only)

Aggregate usage: `requests`, `cost_usd`, `tokens`, `avg_latency_ms`,
`cache_hit_rate`.

## `GET /v1/analytics/by-provider?hours=24` (master only)

Spend and request volume grouped by the provider that served each request.

---

## Ops

| Path | Description |
|---|---|
| `GET /healthz` | Liveness — process is up |
| `GET /readyz` | Readiness — reports Redis/ledger/provider wiring |
| `GET /metrics` | Prometheus exposition (needs `prometheus-client`) |

## Configuration

Every setting is an environment variable prefixed `PRISM_` — see
[`.env.example`](../.env.example) for the full list with defaults.
