"""Async database engine + session factory.

Prism uses SQLAlchemy's async engine. Postgres (asyncpg) is the production
target; SQLite (aiosqlite) is supported for local dev and tests via the same
code path, which is why the ORM avoids Postgres-only constructs.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from prism.db.models import Base


def create_engine(database_url: str) -> AsyncEngine:
    connect_args = {}
    # SQLite needs this to be usable across the async event loop in tests.
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_async_engine(
        database_url, future=True, pool_pre_ping=True, connect_args=connect_args
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def create_all(engine: AsyncEngine) -> None:
    """Create tables if absent. Real deployments should use Alembic migrations;
    this convenience path keeps first-run and tests friction-free."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
