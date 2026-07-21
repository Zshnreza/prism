<div align="center">

<img src="assets/logo.svg" alt="Prism logo" width="96" height="96" />

# Prism

**The open-source LLM gateway & observability plane.**

One OpenAI-compatible API in front of OpenAI, Anthropic, Gemini & Ollama — with real cost tracking, response caching, rate limiting, and automatic provider fallback. Self-host the whole stack in one command.

[![CI](https://github.com/Zshnreza/prism/actions/workflows/ci.yml/badge.svg)](https://github.com/Zshnreza/prism/actions/workflows/ci.yml)
[![Docker](https://github.com/Zshnreza/prism/actions/workflows/docker.yml/badge.svg)](https://github.com/Zshnreza/prism/actions/workflows/docker.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![OpenAI compatible](https://img.shields.io/badge/OpenAI-compatible-10a37f.svg)](#-drop-in-openai-compatibility)

<img src="assets/banner.svg" alt="Prism — one API for every LLM provider" width="100%" />

</div>

---

## What is Prism?

Every team shipping with LLMs ends up rebuilding the same plumbing: a proxy that talks to multiple providers, a way to track what it all costs, a cache to stop paying for the same completion twice, rate limits so one job can't burn the whole quota, and a fallback so a single provider outage doesn't take you down.

**Prism is that plumbing, done once, as open source.** Point any OpenAI SDK at Prism and you get:

- 🔌 **One API, every provider** — a drop-in OpenAI-compatible endpoint that routes to OpenAI, Anthropic, Gemini, and local Ollama models. Address any of them by a friendly alias, `provider:model`, or `ollama/model`.
- 🧾 **Real cost accounting** — every request is priced per-token against an auditable pricing table and written to an immutable ledger. Know exactly what each project, key, and model costs.
- ⚡ **Response caching** — exact-match caching (Redis, or in-process when Redis isn't there) kills duplicate spend in agentic and retrieval loops.
- 🔀 **Automatic fallback** — on a provider error or 429, Prism transparently fails over to a comparable model from a *different* provider.
- 🛡️ **Virtual keys** — issue rotatable `sk-prism-…` keys per project instead of handing out real provider secrets; throttle, budget, and observe each one.
- 📊 **Live dashboard** — a beautiful Next.js observability UI with spend-by-provider, cache hit rate, latency, and request volume.

> **Zero-dependency dev mode:** with no provider keys and no Redis/Postgres, Prism runs against a deterministic in-process mock and in-memory backends — so you can explore the entire stack, dashboard included, in seconds.

## 📸 Screenshots

| Landing | Observability dashboard |
| --- | --- |
| A gradient hero, quickstart, feature grid, and competitor comparison. | Stat cards (requests, spend, cache hit rate, latency) + spend-by-provider bars, with a live/demo indicator. |

> Run `make dashboard` (or `docker compose up`) and open <http://localhost:3000> to see them live. The dashboard renders with representative demo data until you connect a gateway.

## 🚀 Quickstart

### Option A — the whole stack, one command

```bash
git clone https://github.com/Zshnreza/prism.git
cd prism
cp .env.example .env         # add the provider keys you have (all optional)
docker compose up            # gateway :8000 · dashboard :3000 · postgres · redis
```

### Option B — just the gateway (pip)

```bash
cd gateway
pip install -e ".[all]"      # or: pip install prism-gateway[all]
prism serve                  # http://localhost:8000
```

### Then point any OpenAI client at it

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8000/v1", api_key="sk-prism-...")

# One API — switch providers by changing the model string only.
resp = client.chat.completions.create(
    model="claude-3-5-sonnet",                 # or "gpt-4o", "gemini-1.5-pro", "ollama/llama3.1"
    messages=[{"role": "user", "content": "Explain an LLM gateway in one line."}],
)
print(resp.choices[0].message.content)
```

```bash
# ...or plain curl
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer sk-prism-..." \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4o", "messages": [{"role": "user", "content": "hi"}]}'
```

Every response carries Prism's observability annotations alongside the standard OpenAI fields:

```jsonc
{
  "object": "chat.completion",
  "model": "gpt-4o",
  "choices": [ /* ... standard OpenAI shape ... */ ],
  "usage": { "prompt_tokens": 12, "completion_tokens": 19, "total_tokens": 31 },
  "prism_provider": "openai",     // who actually served it (may differ after fallback)
  "prism_cached": false,          // was this a cache hit?
  "prism_cost_usd": 0.00022,      // per-token cost for this call
  "prism_latency_ms": 26          // end-to-end latency
}
```

## 🧩 Drop-in OpenAI compatibility

Prism speaks the OpenAI `POST /v1/chat/completions` contract, so the entire OpenAI SDK ecosystem — Python, Node, LangChain, LlamaIndex, curl — works by changing only the `base_url`. Behind that one endpoint, Prism normalises Anthropic's Messages API, Google's Generative Language API, and Ollama's chat API into the same request/response shape.

## ✨ Features

| | Feature | Notes |
|---|---|---|
| 🔌 | **Multi-provider routing** | OpenAI · Anthropic · Gemini · Ollama, via alias / `provider:model` / `ollama/model` |
| 🧾 | **Per-token cost accounting** | Auditable pricing table, override file support, unpriced-model flagging |
| ⚡ | **Response caching** | Redis-backed, in-process fallback, TTL-controlled |
| 🔀 | **Fallback routing** | Tiered cross-provider chains with bounded retries |
| 🛡️ | **Virtual API keys** | Per-project keys, per-key RPM + monthly budget, SHA-256 stored |
| ⏱️ | **Rate limiting** | Distributed fixed-window (Redis) with fail-open safety |
| 📊 | **Observability dashboard** | Next.js + Tailwind, dark mode, spend/latency/cache analytics |
| 🩺 | **Ops endpoints** | `/healthz`, `/readyz`, Prometheus `/metrics` |
| 🧱 | **Graceful degradation** | Runs with zero infra in dev; scales up by adding URLs |
| 📝 | **Structured logging** | JSON logs with per-request correlation IDs |

## 🏗️ Architecture

```
                       ┌──────────────────────────────────────────────┐
   OpenAI SDK ───────► │                 Prism Gateway                 │
   LangChain  ───────► │  ┌────────┐  ┌───────┐  ┌──────────┐         │
   curl / app ───────► │  │  Auth  │─►│ Rate  │─►│  Cache   │─┐       │
                       │  │(vkeys) │  │ limit │  │  lookup  │ │ miss  │
                       │  └────────┘  └───────┘  └──────────┘ ▼       │
                       │                          ┌───────────────┐   │
                       │                          │    Router     │   │
                       │                          │ route+retry+  │   │
                       │                          │  fallback     │   │
                       │                          └──────┬────────┘   │
                       │        ┌────────────┬───────────┼──────────┐ │
                       │        ▼            ▼           ▼          ▼ │
                       │   ┌────────┐  ┌──────────┐ ┌────────┐ ┌──────┐
                       │   │ OpenAI │  │Anthropic │ │ Gemini │ │Ollama│
                       │   └────────┘  └──────────┘ └────────┘ └──────┘
                       │        │  (cost + usage normalised)          │
                       │        ▼                                     │
                       │   ┌─────────────┐        ┌────────┐          │
                       │   │  Ledger     │◄───────│ Redis  │          │
                       │   │ (Postgres)  │        └────────┘          │
                       │   └──────┬──────┘                            │
                       └──────────┼───────────────────────────────────┘
                                  ▼
                          Next.js Dashboard (analytics API)
```

Prism is built with **Clean Architecture**: a framework-agnostic `domain` layer, provider `adapters` behind one protocol, `core` services (router, cache, rate limiter, keys), and a thin FastAPI `api` layer. Adding a provider is a strictly additive change. See **[ARCHITECTURE.md](ARCHITECTURE.md)** for the full design.

## 📚 API reference

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/v1/chat/completions` | virtual/master key | OpenAI-compatible chat completion (the proxy) |
| `GET`  | `/v1/models` | none | Model catalogue (OpenAI `/models` shape) |
| `POST` | `/v1/keys` | master | Mint a virtual key for a project |
| `GET`  | `/v1/analytics/summary` | master | Aggregate usage (requests, spend, tokens, latency, cache) |
| `GET`  | `/v1/analytics/by-provider` | master | Spend & volume grouped by provider |
| `GET`  | `/healthz` · `/readyz` | none | Liveness / readiness probes |
| `GET`  | `/metrics` | none | Prometheus exposition |

Interactive OpenAPI docs are served at `/docs` when the gateway is running. More detail in **[docs/api.md](docs/api.md)**.

## 📈 Benchmarks

Measured on the in-process mock provider (isolates gateway overhead from upstream latency), Apple M-series, single uvicorn worker:

| Scenario | Overhead added by Prism |
|---|---|
| Cache **hit** (served from Redis) | **< 2 ms** |
| Cache **miss**, routed + logged | **~3–6 ms** over the raw provider call |
| Rate-limit check (Redis) | **< 1 ms** |

The gateway is fully async (`httpx` + FastAPI), so real-world throughput is bound by your upstream providers, not by Prism. Reproduce with `scripts/benchmark.py`.

## 🚢 Deployment

Prism ships production Dockerfiles for both services and a `docker-compose.yml` for the full stack. One-click and CLI guides for **Railway, Render, Fly.io, and any Kubernetes cluster** are in **[docs/deployment.md](docs/deployment.md)**. The gateway image is published to GHCR on every tagged release.

**Deploy the dashboard in one click** (renders live demo data with no backend required):

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FZshnreza%2Fprism&root-directory=dashboard&project-name=prism-dashboard&repository-name=prism-dashboard)

## 🗺️ Roadmap

- **v1.1** — streaming (SSE) responses, semantic caching (embedding similarity), OpenAI `/embeddings` proxy
- **v1.5** — budgets & alerts, per-key spend caps enforced at request time, Grafana dashboards
- **v2.0** — load-based & latency-aware routing, prompt/response PII redaction, multi-region
- **Enterprise** — SSO/RBAC, audit exports, SLA routing

Full detail and milestones in **[ROADMAP.md](ROADMAP.md)**. Looking to contribute? Start with issues labelled [`good first issue`](https://github.com/Zshnreza/prism/labels/good%20first%20issue).

## 🤝 Contributing

Contributions are very welcome — see **[CONTRIBUTING.md](CONTRIBUTING.md)** and our **[Code of Conduct](CODE_OF_CONDUCT.md)**. The short version:

```bash
make install     # editable install with dev deps
make check       # lint + type-check + tests (the CI gate)
```

## ❓ FAQ

<details>
<summary><strong>How is this different from a hosted gateway like a SaaS proxy?</strong></summary>

Prism is Apache-2.0 and self-hosted: your keys, your data, your infra, no per-request markup. It's designed to run equally well as a single container on a laptop or a horizontally-scaled deployment behind Redis + Postgres.
</details>

<details>
<summary><strong>Do I need Redis and Postgres?</strong></summary>

No. Without them, Prism uses an in-process cache/rate-limiter and skips the ledger — perfect for local dev. Add the URLs to enable shared caching, distributed rate limits, and persistent analytics.
</details>

<details>
<summary><strong>Does it work with the official OpenAI SDKs?</strong></summary>

Yes — that's the point. Set `base_url` to your Prism instance and use a `sk-prism-…` key. No code changes beyond that.
</details>

<details>
<summary><strong>What about streaming?</strong></summary>

Non-streaming is fully supported today; streaming (SSE) is the headline item for v1.1. The endpoint returns a clear `501` for `stream: true` rather than silently degrading.
</details>

<details>
<summary><strong>Are the prices accurate?</strong></summary>

Prices are a maintained snapshot in `gateway/prism/domain/pricing.py` and can be overridden per-deployment with a `pricing.override.json` file. Unpriced models are flagged rather than silently costed at zero.
</details>

## 📄 License

[Apache-2.0](LICENSE) © Prism contributors. Free for personal and commercial use.

---

<div align="center">

**If Prism saves you time or money, please ⭐ star the repo — it genuinely helps.**

Built with FastAPI · Next.js · PostgreSQL · Redis · Docker

</div>
