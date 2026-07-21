# Prism — Launch Kit

Copy-paste promotion assets for launch day. Replace `Zshnreza` / links / handles
as needed. Keep the tone honest — Prism's pitch is "the plumbing every LLM team
rebuilds, done once as open source."

---

## GitHub repository metadata

**Description (350 char max):**
> Open-source LLM gateway & observability plane. One OpenAI-compatible API in front of OpenAI, Anthropic, Gemini & Ollama — with cost tracking, caching, rate limiting & automatic fallback. Self-host in one command.

**Topics (20+):**
`llm` `llm-gateway` `openai` `anthropic` `gemini` `ollama` `ai` `ai-gateway`
`observability` `llmops` `fastapi` `nextjs` `python` `typescript` `proxy`
`api-gateway` `cost-optimization` `caching` `rate-limiting` `self-hosted`
`generative-ai` `machine-learning` `developer-tools` `open-source`

---

## Product Hunt

**Name:** Prism
**Tagline (60 char):** One open-source API for every LLM — with cost tracking built in

**Description:**
> Every team shipping with LLMs rebuilds the same plumbing: a multi-provider proxy, cost tracking, a cache, rate limits, and a fallback for outages. Prism is that plumbing, done once, as open source.
>
> Point any OpenAI SDK at Prism and route to OpenAI, Anthropic, Gemini, or local Ollama models through one API. Every request is priced per-token and logged to a dashboard, cached to kill duplicate spend, rate-limited per virtual key, and automatically failed over to another provider on an outage. Self-host the whole stack — gateway, dashboard, Postgres, Redis — in one `docker compose up`.
>
> Apache-2.0. Your keys, your data, your infra, no per-request markup.

**First comment (maker):**
> Hi PH! I built Prism because I kept rewriting the same LLM gateway glue on every project. The thing I most wanted was *honest cost visibility* — per-token, per-project, per-key — without shipping my keys to a SaaS. It runs with zero dependencies in dev (deterministic mock provider) and scales up by just adding Redis + Postgres URLs. Would love feedback on the routing/fallback design. 🙏

---

## Hacker News (Show HN)

**Title:** Show HN: Prism – Open-source LLM gateway with cost tracking and fallback

**Body:**
> Prism is a self-hostable, OpenAI-compatible gateway that sits in front of OpenAI, Anthropic, Gemini, and Ollama. You point any OpenAI SDK at it and get, in one place: per-token cost accounting written to a request ledger, exact-match response caching, per-key rate limiting, and automatic cross-provider fallback on errors/429s.
>
> The design goal was to keep the core small and provider-agnostic: every adapter normalises its vendor's API to one internal shape, so routing, caching, cost, and observability never know which vendor answered. Adding a provider is an additive change.
>
> It runs with no external dependencies in dev (a deterministic mock provider + in-process cache/rate-limiter), and scales horizontally by adding Redis (cache + limits) and Postgres (ledger). Apache-2.0.
>
> Repo: https://github.com/Zshnreza/prism — happy to answer questions about the routing/fallback logic or the cost model.

---

## X / Twitter thread

**1/**
> I kept rebuilding the same LLM gateway on every project: multi-provider routing, cost tracking, caching, rate limits, fallback.
>
> So I open-sourced it. Meet Prism 🔻 — the LLM gateway & observability plane.
>
> One OpenAI-compatible API for OpenAI, Anthropic, Gemini & Ollama. 🧵

**2/**
> Point any OpenAI SDK at Prism and switch providers by changing one string:
>
> `model="gpt-4o"` → `model="claude-3-5-sonnet"` → `model="ollama/llama3.1"`
>
> Same code. Same response shape. Prism normalises every provider under the hood.

**3/**
> Every request is priced per-token and written to an immutable ledger. The dashboard shows spend by provider, cache hit rate, and latency — so you finally know what your AI features actually cost. 🧾

**4/**
> Caching kills duplicate spend in agent/RAG loops. Rate limits protect your quota. And if a provider 429s or falls over, Prism transparently fails over to a comparable model from another vendor. 🔀

**5/**
> Zero-dependency dev mode: no keys, no Redis, no Postgres — the whole stack runs against a deterministic mock so you can explore it in seconds. `docker compose up` for the full thing.

**6/**
> Apache-2.0. Your keys, your data, your infra — no per-request markup.
>
> ⭐ Star it if it's useful: https://github.com/Zshnreza/prism
>
> Feedback and PRs very welcome.

---

## LinkedIn

> 🔻 I just open-sourced **Prism** — an LLM gateway & observability plane.
>
> If you ship features on top of LLMs, you've probably rebuilt the same plumbing more than once: a proxy that talks to multiple providers, a way to track what it all costs, a cache, rate limits, and a fallback for outages.
>
> Prism is that plumbing, done once, as open source:
> • One OpenAI-compatible API in front of OpenAI, Anthropic, Gemini & Ollama
> • Per-token cost accounting on every request, in a live dashboard
> • Response caching + per-key rate limiting
> • Automatic cross-provider fallback on errors
> • Self-host the whole stack in one command (Apache-2.0)
>
> It's built with FastAPI, Next.js, Postgres and Redis, follows a clean provider-adapter architecture, and ships with tests, CI/CD, Docker, and full docs.
>
> Repo (⭐ appreciated): https://github.com/Zshnreza/prism
>
> #opensource #llm #ai #llmops #python #softwareengineering

---

## Reddit (r/LocalLLaMA, r/MachineLearning [P], r/selfhosted)

**Title:** I built an open-source LLM gateway with cost tracking, caching & fallback (self-hostable, Apache-2.0)

**Body:**
> I wanted honest, per-token cost visibility across providers without shipping my API keys to a hosted SaaS — so I built Prism and open-sourced it.
>
> It's an OpenAI-compatible gateway in front of OpenAI, Anthropic, Gemini, and **Ollama** (so you can route some traffic to local models and see the savings). Features: per-token cost ledger + dashboard, exact-match caching, per-key rate limiting, and automatic cross-provider fallback.
>
> Runs with zero external deps in dev (deterministic mock provider), scales with Redis + Postgres. `docker compose up` for the full stack.
>
> Repo: https://github.com/Zshnreza/prism — feedback welcome, especially on the routing/fallback and the pricing model. Happy to add providers people want.

*(Follow each subreddit's self-promotion rules; lead with value, engage in comments.)*

---

## Dev.to / Medium article

**Title:** Building an open-source LLM gateway: routing, cost tracking, and graceful degradation

**Outline:**
1. The problem — the plumbing every LLM team rebuilds
2. Design goals — provider-agnostic core, graceful degradation, honest cost math
3. The provider-adapter pattern (one `ProviderResult` to rule them all)
4. Routing & fallback: retryable vs. non-retryable errors, tiered chains
5. Cost accounting as the trust anchor (auditable pricing, unpriced-model flagging)
6. Caching & rate limiting with Redis + in-process fallback
7. Testing the whole stack with a deterministic mock provider
8. Deploying it: Docker, one command, scaling out
9. What's next (streaming, semantic cache, budgets)

*Canonical link back to the repo; cross-post to Medium with `canonicalUrl`.*
