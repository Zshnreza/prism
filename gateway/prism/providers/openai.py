"""OpenAI (and OpenAI-compatible) provider adapter."""

from __future__ import annotations

import httpx

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult, Usage
from prism.providers.base import BaseProvider, ProviderError


class OpenAIProvider(BaseProvider):
    name = Provider.OPENAI

    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
    ):
        super().__init__(client=client, api_key=api_key, base_url=base_url)

    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        payload: dict = {
            "model": upstream_model,
            "messages": [m.model_dump(exclude_none=True) for m in request.messages],
            "stream": False,
        }
        for field in ("temperature", "top_p", "max_tokens", "stop"):
            value = getattr(request, field)
            if value is not None:
                payload[field] = value

        try:
            resp = await self._client.post(
                f"{self._base_url}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
        except httpx.HTTPError as exc:  # network/timeout — safe to fail over
            raise ProviderError(f"openai transport error: {exc}", retryable=True) from exc

        if resp.status_code >= 400:
            # 4xx (except 429) are client errors and not worth retrying elsewhere.
            retryable = resp.status_code == 429 or resp.status_code >= 500
            raise ProviderError(
                f"openai returned {resp.status_code}: {resp.text[:300]}",
                status=resp.status_code,
                retryable=retryable,
            )

        data = resp.json()
        choice = data["choices"][0]
        usage = data.get("usage", {})
        return ProviderResult(
            content=choice["message"].get("content") or "",
            finish_reason=choice.get("finish_reason", "stop"),
            usage=Usage(
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                total_tokens=usage.get("total_tokens", 0),
            ),
            raw_model=data.get("model", upstream_model),
        )
