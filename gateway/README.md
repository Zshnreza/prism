# prism-gateway

The Python service behind **Prism** — the open-source LLM gateway & observability plane.

One OpenAI-compatible API in front of OpenAI, Anthropic, Gemini and Ollama, with
cost tracking, response caching, rate limiting, and automatic provider fallback.

```bash
pip install "prism-gateway[all]"
prism serve            # starts on :8000
```

Point any OpenAI SDK at `http://localhost:8000/v1` and you're proxied — with a
full request ledger and per-request cost accounting for free.

See the [top-level README](../README.md) for the full documentation, screenshots,
architecture and self-hosting guide.

Licensed under Apache-2.0.
