"""Application factory + composition root.

Everything is wired here and only here: settings drive which backends are
constructed, they're placed on ``app.state``, and the routers consume them via
dependencies. Optional backends (Redis, Postgres) degrade gracefully so ``prism``
runs with zero infrastructure in development and scales up in production by
simply providing the URLs.
"""

from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator

import httpx
from fastapi import FastAPI

from prism import __version__
from prism.api.v1 import admin, chat, health
from prism.config import Settings, get_settings
from prism.core.cache import ResponseCache
from prism.core.keys import KeyManager
from prism.core.ratelimit import RateLimiter
from prism.core.router import Router
from prism.db.base import create_all, create_engine, create_session_factory
from prism.db.repository import KeyStore, Repository
from prism.domain.pricing import load_overrides
from prism.logging import configure_logging, get_logger
from prism.middleware import RequestContextMiddleware
from prism.providers.registry import ProviderRegistry

log = get_logger("prism.main")


def _should_use_mock(settings: Settings) -> bool:
    """Use the zero-cost mock provider only in dev when no real keys exist."""
    has_real_key = any(
        [settings.openai_api_key, settings.anthropic_api_key, settings.gemini_api_key]
    )
    return settings.environment == "development" and not has_real_key


async def _try_connect_redis(url: str):
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(url, decode_responses=True)
        await client.ping()
        log.info("connected to redis", extra={"url": url})
        return client
    except Exception as exc:  # noqa: BLE001 — Redis is optional
        log.warning("redis unavailable, using in-process backends", extra={"error": str(exc)})
        return None


async def _try_connect_db(settings: Settings):
    try:
        engine = create_engine(settings.database_url)
        await create_all(engine)
        session_factory = create_session_factory(engine)
        log.info("ledger ready", extra={"backend": settings.database_url.split("://")[0]})
        return engine, session_factory
    except Exception as exc:  # noqa: BLE001 — ledger is optional (proxy still works)
        log.warning("database unavailable, running without ledger", extra={"error": str(exc)})
        return None, None


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.validate_runtime()
    configure_logging(level=settings.log_level, json_output=settings.log_json)
    load_overrides()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        use_mock = _should_use_mock(settings)
        if use_mock:
            log.warning("no provider keys set — serving with the in-process MOCK provider")

        http_client = httpx.AsyncClient(timeout=settings.request_timeout_seconds)
        redis = await _try_connect_redis(settings.redis_url)
        engine, session_factory = await _try_connect_db(settings)

        registry = ProviderRegistry(settings, client=http_client, use_mock=use_mock)
        repository = Repository(session_factory) if session_factory else None
        key_store = KeyStore(session_factory) if session_factory else None

        app.state.settings = settings
        app.state.http_client = http_client
        app.state.redis = redis
        app.state.registry = registry
        app.state.repository = repository
        app.state.router = Router(registry, max_retries=settings.max_retries)
        app.state.cache = ResponseCache(
            redis=redis, ttl_seconds=settings.cache_ttl_seconds, enabled=settings.cache_enabled
        )
        app.state.rate_limiter = RateLimiter(
            redis=redis, default_rpm=settings.rate_limit_rpm, enabled=settings.rate_limit_enabled
        )
        app.state.key_manager = KeyManager(
            master_key=settings.master_key,
            store=key_store,
            require_client_key=settings.require_client_key,
        )

        try:
            yield
        finally:
            await http_client.aclose()
            if redis is not None:
                with contextlib.suppress(Exception):
                    await redis.aclose()
            if engine is not None:
                await engine.dispose()

    app = FastAPI(
        title="Prism Gateway",
        version=__version__,
        description="The open-source LLM gateway & observability plane.",
        lifespan=lifespan,
    )
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health.router)
    app.include_router(chat.router, prefix="/v1")
    app.include_router(admin.router, prefix="/v1")

    @app.get("/", tags=["ops"])
    async def root() -> dict:
        return {
            "name": "prism-gateway",
            "version": __version__,
            "docs": "/docs",
            "chat": "/v1/chat/completions",
        }

    return app


# Uvicorn entrypoint: ``uvicorn prism.main:app``
app = create_app()
