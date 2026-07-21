"""``POST /v1/chat/completions`` — the OpenAI-compatible proxy endpoint.

This is the single hot path. It composes the core services in order:
cache lookup → route+complete → cache store → ledger write. Each concern is a
small collaborator so the endpoint reads like the request lifecycle it is.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from prism.api.deps import enforce_rate_limit
from prism.core.cache import cache_key
from prism.core.keys import Principal
from prism.core.router import AllProvidersFailedError
from prism.db.repository import LogEntry
from prism.domain.models import ChatCompletionRequest, ChatCompletionResponse
from prism.logging import get_logger
from prism.providers.registry import UnknownModelError

router = APIRouter(tags=["chat"])
log = get_logger("prism.api.chat")


@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion(
    body: ChatCompletionRequest,
    request: Request,
    principal: Principal = Depends(enforce_rate_limit),
) -> ChatCompletionResponse:
    state = request.app.state

    if body.stream:
        # Streaming is on the 1.1 roadmap; fail loudly rather than silently
        # returning a non-streamed body a client won't parse.
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Streaming responses are not yet supported (tracked for v1.1).",
        )

    key = cache_key(body.cache_dimensions())

    cached = await state.cache.get(key)
    if cached is not None:
        await _record(state, principal, body, cached, cached=True)
        return cached

    try:
        response = await state.router.complete(body)
    except UnknownModelError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AllProvidersFailedError as exc:
        await _record(state, principal, body, None, status_="error", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"All upstream providers failed. {exc}",
        ) from exc

    await state.cache.set(key, response)
    await _record(state, principal, body, response, cached=False)
    return response


async def _record(
    state,
    principal: Principal,
    body: ChatCompletionRequest,
    response: ChatCompletionResponse | None,
    *,
    cached: bool = False,
    status_: str = "ok",
    error: str | None = None,
) -> None:
    """Persist a ledger row. Never let logging failure break the response."""
    if state.repository is None:
        return
    try:
        usage = response.usage if response else None
        await state.repository.record(
            LogEntry(
                project=principal.project,
                key_id=principal.key_id,
                requested_model=body.model,
                served_provider=response.prism_provider.value
                if response and response.prism_provider
                else "",
                served_model=response.model if response else "",
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                cost_usd=response.prism_cost_usd if response else 0.0,
                latency_ms=response.prism_latency_ms if response else 0,
                cached=cached,
                status=status_,
                error=error,
            )
        )
    except Exception as exc:  # noqa: BLE001
        log.warning("failed to write request log", extra={"error": str(exc)})
