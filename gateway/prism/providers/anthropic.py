"""Anthropic (Claude Messages API) provider adapter.

Anthropic's wire format differs from OpenAI's in two ways we must reconcile:
1. The system prompt is a top-level ``system`` string, not a message with
   ``role: system``.
2. ``max_tokens`` is required.
"""

from __future__ import annotations

import httpx

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult, Usage
from prism.providers.base import BaseProvider, ProviderError

_ANTHROPIC_VERSION = "2023-06-01"
_DEFAULT_MAX_TOKENS = 1024


class AnthropicProvider(BaseProvider):
    name = Provider.ANTHROPIC

    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        api_key: str = "",
        base_url: str = "https://api.anthropic.com/v1",
    ):
        super().__init__(client=client, api_key=api_key, base_url=base_url)

    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        system_parts = [m.content for m in request.messages if m.role == "system" and m.content]
        turns = [
            {"role": m.role, "content": m.content or ""}
            for m in request.messages
            if m.role in ("user", "assistant")
        ]
        payload: dict = {
            "model": upstream_model,
            "messages": turns,
            "max_tokens": request.max_tokens or _DEFAULT_MAX_TOKENS,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.top_p is not None:
            payload["top_p"] = request.top_p

        try:
            resp = await self._client.post(
                f"{self._base_url}/messages",
                json=payload,
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": _ANTHROPIC_VERSION,
                },
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"anthropic transport error: {exc}", retryable=True) from exc

        if resp.status_code >= 400:
            retryable = resp.status_code == 429 or resp.status_code >= 500
            raise ProviderError(
                f"anthropic returned {resp.status_code}: {resp.text[:300]}",
                status=resp.status_code,
                retryable=retryable,
            )

        data = resp.json()
        # Content is a list of blocks; concatenate the text blocks.
        text = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        usage = data.get("usage", {})
        prompt_tokens = usage.get("input_tokens", 0)
        completion_tokens = usage.get("output_tokens", 0)
        return ProviderResult(
            content=text,
            finish_reason=_map_stop_reason(data.get("stop_reason")),
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
            raw_model=data.get("model", upstream_model),
        )


def _map_stop_reason(reason: str | None) -> str:
    return {
        "end_turn": "stop",
        "max_tokens": "length",
        "stop_sequence": "stop",
        "tool_use": "tool_calls",
    }.get(reason or "", "stop")
