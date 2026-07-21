# Deployment Guide

Prism is a stateless gateway plus a Next.js dashboard. All shared state lives in
Redis (cache, rate limits) and Postgres (ledger), so you scale by running more
gateway replicas behind a load balancer.

## Docker Compose (recommended to start)

```bash
cp .env.example .env      # set PRISM_MASTER_KEY + provider keys
docker compose up --build # gateway :8000 · dashboard :3000 · postgres · redis
```

The gateway image includes a container `HEALTHCHECK` on `/healthz`.

## Standalone container (gateway only)

```bash
docker build -t prism-gateway ./gateway
docker run -p 8000:8000 \
  -e PRISM_ENVIRONMENT=production \
  -e PRISM_MASTER_KEY=your-long-random-key \
  -e PRISM_DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/prism \
  -e PRISM_REDIS_URL=redis://host:6379/0 \
  -e PRISM_OPENAI_API_KEY=sk-... \
  prism-gateway
```

Prebuilt images are published to GHCR on every tagged release:
`ghcr.io/zshnreza/prism/gateway:<version>`.

## Railway

1. New Project → Deploy from GitHub → select this repo.
2. Add **PostgreSQL** and **Redis** plugins (Railway injects their URLs).
3. Set the gateway service root to `/gateway`, and env vars:
   `PRISM_ENVIRONMENT=production`, `PRISM_MASTER_KEY`, `PRISM_DATABASE_URL`
   (map from the Postgres plugin, prefix `postgresql+asyncpg://`),
   `PRISM_REDIS_URL`, and your provider keys.
4. Deploy. Add a second service with root `/dashboard` for the UI.

## Render

- **Gateway:** New → Web Service → root `gateway`, Docker runtime. Add a Render
  Postgres and Key-Value (Redis) instance and wire the URLs as above.
- **Dashboard:** New → Web Service → root `dashboard`, Docker runtime, with
  `PRISM_GATEWAY_URL` pointing at the gateway service and `PRISM_ADMIN_KEY`.

## Fly.io

```bash
cd gateway
fly launch --no-deploy           # generates fly.toml
fly postgres create && fly redis create
fly secrets set PRISM_MASTER_KEY=... PRISM_OPENAI_API_KEY=...
fly deploy
```

Set `PRISM_DATABASE_URL` / `PRISM_REDIS_URL` from the attached resources.

## Kubernetes

Prism containers are 12-factor and stateless. A minimal setup:

- A `Deployment` for the gateway (N replicas) + `Service` + `Ingress` (TLS).
- Managed Postgres and Redis, or in-cluster operators.
- Env from a `Secret` (`PRISM_MASTER_KEY`, provider keys) and a `ConfigMap`
  (non-secret settings).
- Liveness probe `GET /healthz`, readiness probe `GET /readyz`.
- Optionally scrape `GET /metrics` with Prometheus.

A Helm chart is on the v3.0 roadmap.

## The dashboard

The dashboard talks to the gateway **server-side** using:

- `PRISM_GATEWAY_URL` — internal URL of the gateway (e.g. `http://gateway:8000`)
- `PRISM_ADMIN_KEY` — the master key (used only for read-only analytics calls)

If unset or unreachable, the dashboard renders representative demo data and
labels it as such — it never shows a broken page.

## Production checklist

See the hardening checklist in [SECURITY.md](../SECURITY.md) before going live.
