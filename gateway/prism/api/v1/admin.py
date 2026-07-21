"""Admin + analytics API (master-key only).

Powers the dashboard: usage summaries, per-provider breakdowns, and virtual-key
minting. Kept separate from the hot chat path and guarded by ``require_admin``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from prism.api.deps import require_admin
from prism.core.keys import Principal, generate_virtual_key
from prism.providers.registry import ProviderRegistry

router = APIRouter(tags=["admin"])


class CreateKeyRequest(BaseModel):
    project: str = Field(min_length=1, max_length=128)
    name: str = ""
    rpm: int | None = None
    monthly_budget_usd: float | None = None


class CreateKeyResponse(BaseModel):
    key_id: str
    api_key: str  # shown exactly once
    project: str


@router.get("/analytics/summary")
async def analytics_summary(
    request: Request,
    hours: int = Query(default=24, ge=1, le=24 * 90),
    project: str | None = None,
    _: Principal = Depends(require_admin),
) -> dict:
    repo = request.app.state.repository
    if repo is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "No ledger configured.")
    return await repo.summary(since_hours=hours, project=project)


@router.get("/analytics/by-provider")
async def analytics_by_provider(
    request: Request,
    hours: int = Query(default=24, ge=1, le=24 * 90),
    _: Principal = Depends(require_admin),
) -> list[dict]:
    repo = request.app.state.repository
    if repo is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "No ledger configured.")
    return await repo.group_by_provider(since_hours=hours)


@router.post("/keys", response_model=CreateKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_key(
    body: CreateKeyRequest,
    request: Request,
    _: Principal = Depends(require_admin),
) -> CreateKeyResponse:
    repo = request.app.state.repository
    if repo is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "No ledger configured.")
    plaintext, key_hash = generate_virtual_key()
    key_id = await repo.create_key(
        key_hash=key_hash,
        project=body.project,
        name=body.name,
        rpm=body.rpm,
        monthly_budget_usd=body.monthly_budget_usd,
    )
    return CreateKeyResponse(key_id=key_id, api_key=plaintext, project=body.project)


@router.get("/models")
async def list_models(request: Request) -> dict:
    """Public model catalogue (also OpenAI ``/models``-shaped for SDK probing)."""
    registry: ProviderRegistry = request.app.state.registry
    return {
        "object": "list",
        "data": [
            {"id": m, "object": "model", "owned_by": "prism"} for m in registry.known_models()
        ],
    }
