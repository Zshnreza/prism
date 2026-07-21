"""Shared pytest fixtures.

Tests run the *entire* stack in-process against the deterministic mock provider
and a throwaway SQLite ledger — no network, no Docker, no API keys. This is what
lets CI validate routing, caching, cost accounting and the HTTP contract on every
commit in under a second.
"""

from __future__ import annotations

import httpx
import pytest

from prism.config import Settings
from prism.core.router import Router
from prism.providers.registry import ProviderRegistry


@pytest.fixture
def settings(tmp_path) -> Settings:
    db = tmp_path / "prism-test.db"
    return Settings(
        environment="development",
        database_url=f"sqlite+aiosqlite:///{db}",
        redis_url="redis://127.0.0.1:1/0",  # intentionally unreachable -> in-proc fallback
        master_key="test-master-key",
        require_client_key=True,
        cache_ttl_seconds=60,
        rate_limit_rpm=1000,
        # no provider keys -> mock provider engages
        openai_api_key="",
        anthropic_api_key="",
        gemini_api_key="",
    )


@pytest.fixture
async def mock_registry(settings) -> ProviderRegistry:
    async with httpx.AsyncClient() as client:
        yield ProviderRegistry(settings, client=client, use_mock=True)


@pytest.fixture
async def router(mock_registry) -> Router:
    return Router(mock_registry, max_retries=2)


@pytest.fixture
def client(settings):
    """A TestClient bound to a fully wired app (runs lifespan startup/shutdown)."""
    from fastapi.testclient import TestClient

    from prism.main import create_app

    app = create_app(settings)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer test-master-key"}
