# Roadmap

Prism's direction is public and shaped by community feedback. Dates are targets,
not promises. Vote with 👍 on the issues that matter to you.

## ✅ v1.0 — Foundation (shipped)

OpenAI-compatible gateway · multi-provider routing · fallback · cost accounting ·
caching · rate limiting · virtual keys · request ledger · observability dashboard
· Docker + CI/CD · docs.

## 🚧 v1.1 — Streaming & smarter caching

- [ ] **Streaming (SSE)** responses end to end (`stream: true`)
- [ ] **Semantic caching** — embedding-similarity hits behind the existing flag
- [ ] **`/v1/embeddings`** proxy with the same cost/observability treatment
- [ ] **Per-request cache controls** (bypass / force-refresh headers)
- [ ] CSV/JSON **export** of ledger slices from the dashboard

## 🔭 v1.5 — Budgets, alerts & dashboards

- [ ] **Hard budget enforcement** — reject/route-down when a key exceeds its
      monthly cap at request time
- [ ] **Alerting** — webhook/Slack notifications on spend and error-rate spikes
- [ ] **Grafana** dashboards + richer Prometheus metrics
- [ ] **Notifications center** and per-project **settings** in the dashboard
- [ ] **Full-text search** over the request ledger

## 🌐 v2.0 — Intelligent routing

- [ ] **Latency-aware & load-based routing** (not just static fallback order)
- [ ] **Quality/price routing policies** (cheapest-that-passes-eval)
- [ ] **PII redaction** of prompts/responses before logging
- [ ] **Multi-region** deployment guide + active-active Redis
- [ ] **Plugin system** for custom pre/post-processors

## 🏢 v3.0 / Enterprise Edition

- [ ] **SSO + RBAC** (Auth0/Clerk/OIDC), team management
- [ ] **Audit log exports** and compliance reporting (SOC2-friendly)
- [ ] **SLA-based routing** and provider health scoring
- [ ] **Kubernetes Helm chart** + Terraform modules

## ☁️ Beyond

- **Cloud version** — hosted Prism for teams who don't want to self-host
- **Mobile app** — spend & alerts on the go
- **Browser extension** — inspect LLM calls from the browser
- **API platform & marketplace** — shareable routing policies and provider packs

---

Have an idea that isn't here? [Open a feature request](https://github.com/Zshnreza/prism/issues/new?template=feature_request.yml)
or start a [Discussion](https://github.com/Zshnreza/prism/discussions).
