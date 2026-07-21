# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-07-21

The first stable release. Prism is a production-ready, self-hostable LLM gateway
and observability plane.

### Added

- **OpenAI-compatible gateway** — `POST /v1/chat/completions` as a drop-in proxy.
- **Multi-provider routing** — OpenAI, Anthropic, Gemini, and Ollama adapters
  behind a single provider protocol; alias, `provider:model`, and `ollama/model`
  addressing.
- **Automatic fallback** — tiered cross-provider fallback chains with bounded
  retries and retryable/non-retryable error handling.
- **Per-token cost accounting** — auditable pricing table with per-deployment
  overrides and unpriced-model flagging; cost annotated on every response.
- **Response caching** — exact-match cache with a Redis primary and in-process
  LRU fallback.
- **Distributed rate limiting** — fixed-window per-key limiter (Redis) with
  fail-open safety and per-key RPM overrides.
- **Virtual API keys** — per-project `sk-prism-…` keys with RPM and monthly
  budget fields; SHA-256 storage; master-key minting via `POST /v1/keys`.
- **Request ledger + analytics** — append-only Postgres ledger and
  `/v1/analytics/*` aggregation endpoints.
- **Observability dashboard** — Next.js + Tailwind UI with dark mode, spend,
  latency, cache-hit, and by-provider views; renders demo data with no gateway.
- **Ops** — `/healthz`, `/readyz`, Prometheus `/metrics`, structured JSON logs
  with per-request correlation IDs.
- **Zero-dependency dev mode** — deterministic mock provider + in-process
  backends so the full stack runs with no keys and no infrastructure.
- **Infra & CI/CD** — production Dockerfiles, one-command `docker compose` stack,
  GitHub Actions for tests/lint/format/types, Docker publish, and releases.
- **Docs** — README, ARCHITECTURE, CONTRIBUTING, SECURITY, ROADMAP, deployment
  and API guides; issue/PR templates; Dependabot.

[1.0.0]: https://github.com/Zshnreza/prism/releases/tag/v1.0.0
