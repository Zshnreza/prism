"""FastAPI dependencies.

All shared services are constructed once during app startup and stashed on
``app.state`` (see :mod:`prism.main`). These helpers expose them to path
operations and enforce authentication + rate limiting.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, Request, status

from prism.core.keys import KeyManager, Principal
from prism.core.ratelimit import RateLimiter


def _state(request: Request):
    return request.app.state


async def get_principal(
    request: Request,
    authorization: str | None = Header(default=None),
) -> Principal:
    """Authenticate the caller from a ``Bearer`` token (OpenAI-SDK compatible)."""
    key_manager: KeyManager = _state(request).key_manager
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    principal = await key_manager.authenticate(token)
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


async def enforce_rate_limit(
    request: Request,
    principal: Principal = Depends(get_principal),
) -> Principal:
    limiter: RateLimiter = _state(request).rate_limiter
    result = await limiter.check(principal.key_id, rpm=principal.rpm)
    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded.",
            headers={
                "Retry-After": str(result.reset_seconds),
                "X-RateLimit-Limit": str(result.limit),
                "X-RateLimit-Remaining": str(result.remaining),
            },
        )
    return principal


async def require_admin(principal: Principal = Depends(get_principal)) -> Principal:
    if not principal.is_master:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin (master key) required for this endpoint.",
        )
    return principal
