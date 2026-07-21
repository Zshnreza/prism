"""Data access for the ledger + analytics aggregations.

The analytics queries live here (not in the API layer) so the SQL is testable in
isolation and the API stays a thin translation layer. All methods are async and
take an ``AsyncSession``.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, func, select

from prism.core.keys import Principal
from prism.db.models import RequestLog, VirtualKey


@dataclass
class LogEntry:
    project: str
    key_id: str
    requested_model: str
    served_provider: str
    served_model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    latency_ms: int
    cached: bool
    status: str = "ok"
    error: str | None = None


class KeyStore:
    """Adapts :class:`VirtualKey` rows to :class:`Principal` for the KeyManager."""

    def __init__(self, session_factory):
        self._session_factory = session_factory

    async def get_by_hash(self, key_hash: str) -> Principal | None:
        async with self._session_factory() as session:
            row = await session.scalar(
                select(VirtualKey).where(
                    VirtualKey.key_hash == key_hash, VirtualKey.active.is_(True)
                )
            )
            if row is None:
                return None
            return Principal(
                key_id=row.id,
                project=row.project,
                rpm=row.rpm,
                monthly_budget_usd=row.monthly_budget_usd,
            )


class Repository:
    def __init__(self, session_factory):
        self._session_factory = session_factory

    # --- writes ------------------------------------------------------------
    async def record(self, entry: LogEntry) -> None:
        async with self._session_factory() as session:
            session.add(
                RequestLog(
                    id=uuid.uuid4().hex,
                    project=entry.project,
                    key_id=entry.key_id,
                    requested_model=entry.requested_model,
                    served_provider=entry.served_provider,
                    served_model=entry.served_model,
                    prompt_tokens=entry.prompt_tokens,
                    completion_tokens=entry.completion_tokens,
                    total_tokens=entry.total_tokens,
                    cost_usd=entry.cost_usd,
                    latency_ms=entry.latency_ms,
                    cached=entry.cached,
                    status=entry.status,
                    error=entry.error,
                )
            )
            await session.commit()

    async def create_key(
        self,
        *,
        key_hash: str,
        project: str,
        name: str = "",
        rpm: int | None = None,
        monthly_budget_usd: float | None = None,
    ) -> str:
        key_id = "key_" + uuid.uuid4().hex[:16]
        async with self._session_factory() as session:
            session.add(
                VirtualKey(
                    id=key_id,
                    key_hash=key_hash,
                    project=project,
                    name=name,
                    rpm=rpm,
                    monthly_budget_usd=monthly_budget_usd,
                )
            )
            await session.commit()
        return key_id

    # --- analytics ---------------------------------------------------------
    async def summary(self, *, since_hours: int = 24, project: str | None = None) -> dict:
        since = datetime.now(UTC) - timedelta(hours=since_hours)
        async with self._session_factory() as session:
            conds = [RequestLog.created_at >= since]
            if project:
                conds.append(RequestLog.project == project)
            row = (
                await session.execute(
                    select(
                        func.count(RequestLog.id),
                        func.coalesce(func.sum(RequestLog.cost_usd), 0.0),
                        func.coalesce(func.sum(RequestLog.total_tokens), 0),
                        func.coalesce(func.avg(RequestLog.latency_ms), 0.0),
                        func.coalesce(func.sum(case((RequestLog.cached, 1), else_=0)), 0),
                    ).where(*conds)
                )
            ).one()
            requests, cost, tokens, avg_latency, cached = row
            return {
                "requests": int(requests),
                "cost_usd": round(float(cost), 6),
                "tokens": int(tokens),
                "avg_latency_ms": round(float(avg_latency), 1),
                "cache_hit_rate": round(cached / requests, 4) if requests else 0.0,
            }

    async def group_by_provider(self, *, since_hours: int = 24) -> list[dict]:
        since = datetime.now(UTC) - timedelta(hours=since_hours)
        async with self._session_factory() as session:
            rows = (
                await session.execute(
                    select(
                        RequestLog.served_provider,
                        func.count(RequestLog.id),
                        func.coalesce(func.sum(RequestLog.cost_usd), 0.0),
                    )
                    .where(RequestLog.created_at >= since, RequestLog.served_provider != "")
                    .group_by(RequestLog.served_provider)
                    .order_by(func.sum(RequestLog.cost_usd).desc())
                )
            ).all()
            return [
                {"provider": p, "requests": int(c), "cost_usd": round(float(cost), 6)}
                for p, c, cost in rows
            ]
