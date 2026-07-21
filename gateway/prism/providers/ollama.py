"""Ollama provider adapter for locally hosted open-weight models.

Ollama needs no API key; ``configured`` is therefore always true and the base
URL alone determines reachability. This is what lets Prism route a portion of
traffic to free local models and quantify the savings on the dashboard.
"""

from __future__ import annotations

import httpx

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult, Usage
from prism.providers.base import BaseProvider, ProviderError, estimate_tokens


class OllamaProvider(BaseProvider):
    name = Provider.OLLAMA

    def __init__(self, *, client: httpx.AsyncClient, base_url: str = "http://localhost:11434"):
        super().__init__(client=client, api_key="local", base_url=base_url)

    @property
    def configured(self) -> bool:
        return bool(self._base_url)

    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        payload = {
            "model": upstream_model,
            "messages": [{"role": m.role, "content": m.content or ""} for m in request.messages],
            "stream": False,
        }
        options: dict = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        if request.top_p is not None:
            options["top_p"] = request.top_p
        if request.max_tokens is not None:
            options["num_predict"] = request.max_tokens
        if options:
            payload["options"] = options

        try:
            resp = await self._client.post(f"{self._base_url}/api/chat", json=payload)
        except httpx.HTTPError as exc:
            raise ProviderError(f"ollama transport error: {exc}", retryable=True) from exc

        if resp.status_code >= 400:
            raise ProviderError(
                f"ollama returned {resp.status_code}: {resp.text[:300]}",
                status=resp.status_code,
                retryable=resp.status_code >= 500,
            )

        data = resp.json()
        text = data.get("message", {}).get("content", "")
        prompt_tokens = data.get("prompt_eval_count", estimate_tokens(str(payload)))
        completion_tokens = data.get("eval_count", estimate_tokens(text))
        return ProviderResult(
            content=text,
            finish_reason="stop",
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
            raw_model=upstream_model,
        )
