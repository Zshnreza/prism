"""Liveness/readiness probes and Prometheus metrics exposure."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from prism import __version__
from prism.domain.models import Provider

router = APIRouter(tags=["ops"])


@router.get("/healthz")
async def healthz() -> dict:
    """Liveness: the process is up. Cheap and dependency-free."""
    return {"status": "ok", "version": __version__}


@router.get("/readyz")
async def readyz(request: Request) -> dict:
    """Readiness: report which optional backends are wired in."""
    state = request.app.state
    return {
        "status": "ok",
        "version": __version__,
        "redis": state.redis is not None,
        "ledger": state.repository is not None,
        "providers": {p.value: state.registry.is_configured(p) for p in Provider},
    }


@router.get("/metrics")
async def metrics(request: Request) -> Response:
    """Prometheus exposition. Uses prometheus_client if installed."""
    try:
        from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
    except ImportError:
        return Response("prometheus_client not installed", status_code=501)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
