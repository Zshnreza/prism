"""Google Gemini (Generative Language API) provider adapter."""

from __future__ import annotations

import httpx

from prism.domain.models import ChatCompletionRequest, Provider, ProviderResult, Usage
from prism.providers.base import BaseProvider, ProviderError, estimate_tokens


class GeminiProvider(BaseProvider):
    name = Provider.GEMINI

    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        api_key: str = "",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
    ):
        super().__init__(client=client, api_key=api_key, base_url=base_url)

    async def chat(self, request: ChatCompletionRequest, *, upstream_model: str) -> ProviderResult:
        contents = []
        system_instruction = None
        for m in request.messages:
            if m.role == "system":
                system_instruction = {"parts": [{"text": m.content or ""}]}
                continue
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content or ""}]})

        payload: dict = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction
        gen_config: dict = {}
        if request.temperature is not None:
            gen_config["temperature"] = request.temperature
        if request.top_p is not None:
            gen_config["topP"] = request.top_p
        if request.max_tokens is not None:
            gen_config["maxOutputTokens"] = request.max_tokens
        if gen_config:
            payload["generationConfig"] = gen_config

        url = f"{self._base_url}/models/{upstream_model}:generateContent"
        try:
            resp = await self._client.post(
                url, json=payload, headers={"x-goog-api-key": self._api_key}
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"gemini transport error: {exc}", retryable=True) from exc

        if resp.status_code >= 400:
            retryable = resp.status_code == 429 or resp.status_code >= 500
            raise ProviderError(
                f"gemini returned {resp.status_code}: {resp.text[:300]}",
                status=resp.status_code,
                retryable=retryable,
            )

        data = resp.json()
        candidates = data.get("candidates", [])
        text = ""
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts)
        meta = data.get("usageMetadata", {})
        prompt_tokens = meta.get("promptTokenCount", estimate_tokens(str(payload)))
        completion_tokens = meta.get("candidatesTokenCount", estimate_tokens(text))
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
