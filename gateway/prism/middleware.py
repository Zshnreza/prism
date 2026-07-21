"""Cross-cutting HTTP middleware: request IDs, access logging, error shaping."""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from prism.logging import get_logger, request_id_ctx

log = get_logger("prism.access")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assign each request a correlation id, time it, and log one access line.

    The id is echoed back as ``X-Request-ID`` and bound to the logging context so
    every downstream log line for this request carries it.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        token = request_id_ctx.set(rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:  # noqa: BLE001 — last-resort guard, never leak a stack trace
            log.exception("unhandled error", extra={"path": request.url.path})
            response = JSONResponse(
                {"error": {"message": "Internal server error", "type": "internal_error"}},
                status_code=500,
            )
        duration_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Request-ID"] = rid
        # Skip noise from health probes to keep logs signal-dense.
        if not request.url.path.endswith(("/healthz", "/readyz", "/metrics")):
            log.info(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        request_id_ctx.reset(token)
        return response
