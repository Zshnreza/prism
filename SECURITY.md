# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 1.x     | ✅        |
| < 1.0   | ❌        |

## Reporting a vulnerability

**Please do not open a public issue for security vulnerabilities.**

Report privately via [GitHub Security Advisories](https://github.com/Zshnreza/prism/security/advisories/new).
We aim to acknowledge within **48 hours** and to ship a fix or mitigation for
confirmed high-severity issues within **7 days**. We'll credit you in the
advisory unless you prefer to remain anonymous.

When reporting, please include: affected version/commit, a description and
impact assessment, and a minimal reproduction if possible.

## How Prism handles secrets

- **Provider keys** live only in server-side environment variables and are never
  logged, echoed, or returned in API responses.
- **Virtual keys** (`sk-prism-…`) are shown to the operator exactly once at
  creation; only a **SHA-256 hash** is stored. Prism cannot recover a lost key —
  rotate by minting a new one.
- **Master-key comparison** uses `secrets.compare_digest` to avoid timing leaks.
- **Logs** carry a correlation `request_id` and metadata, never prompt/response
  bodies or credentials by default.

## Security hardening checklist (self-hosting)

- [ ] Set a long, random `PRISM_MASTER_KEY` (the service refuses to start in
      production without one when client keys are required).
- [ ] Run with `PRISM_ENVIRONMENT=production` (enforces safe logging + config).
- [ ] Terminate TLS at your ingress / load balancer; never expose the gateway
      over plain HTTP on a public network.
- [ ] Put the admin/analytics routes behind network policy in addition to the
      master key.
- [ ] Use managed Postgres/Redis with auth enabled and private networking.
- [ ] Scope provider keys to the minimum needed and rotate regularly.
- [ ] Keep the container image current (Dependabot is enabled in this repo).
- [ ] Set per-key `rpm` and `monthly_budget_usd` limits to bound blast radius.

## Dependencies

Automated dependency updates run weekly via Dependabot for pip, npm, GitHub
Actions, and Docker. CI runs on every PR.
