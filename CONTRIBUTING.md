# Contributing to Prism

First off — thank you! Prism gets better because people like you file issues,
improve docs, and send PRs. This guide gets you productive fast.

## Ways to contribute

- 🐛 **Report bugs** with the bug template — a minimal repro is gold.
- ✨ **Propose features** with the feature template.
- 📝 **Improve docs** — typos to whole guides, all welcome.
- 🔌 **Add a provider** — see "Adding a provider" below; it's the most impactful
  contribution and, by design, one of the easiest.
- 🌱 **Pick a [`good first issue`](https://github.com/Zshnreza/prism/labels/good%20first%20issue).**

## Development setup

Requirements: Python 3.11+ and Node 20+ (only for the dashboard).

```bash
git clone https://github.com/Zshnreza/prism.git
cd prism

# Gateway
make install          # editable install with dev deps (ruff, mypy, pytest)
make dev              # run the gateway with hot reload on :8000

# Dashboard (optional)
make dashboard        # npm install + next dev on :3000
```

With no provider keys set, the gateway serves via the deterministic mock
provider, so you can develop and test the whole flow offline.

## The local CI gate

Before opening a PR, make sure this passes — it's exactly what CI runs:

```bash
make check            # ruff lint + ruff format check + mypy + pytest
```

Individual targets: `make lint`, `make format`, `make typecheck`, `make test`,
`make cov`.

## Adding a provider

1. Create `gateway/prism/providers/<name>.py` subclassing `BaseProvider` and
   returning a normalised `ProviderResult` from `chat()`.
2. Register it in `providers/registry.py` (`__init__`, `_MODEL_MAP`, and the
   relevant `_FALLBACK_TIERS`).
3. Add pricing entries in `domain/pricing.py`.
4. Add tests — mirror `tests/test_router.py`'s patterns.

Because everything downstream consumes `ProviderResult`, that's the whole change.

## Coding standards

- **Style:** `ruff format` (100-col) — run `make format`.
- **Lint:** `ruff check` must pass. **Types:** `mypy` (advisory in 1.x, please try).
- **Tests:** new behaviour needs tests; bug fixes need a regression test.
- **Comments** explain *why*, not *what*. Keep them where the constraint lives.

## Commit & PR conventions

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(router): add latency-aware provider selection
fix(cache): treat null sampling params as equal for keys
docs(readme): clarify zero-dependency dev mode
test(ratelimit): cover per-key override precedence
```

Keep PRs focused, fill in the template, and link the issue you're closing.

## Code of Conduct

By participating you agree to uphold our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

By contributing, you agree that your contributions are licensed under the
project's [Apache-2.0](LICENSE) license.
