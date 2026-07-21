# syntax=docker/dockerfile:1
# Multi-stage build: a slim, non-root production image for the Prism gateway.

FROM python:3.14-slim AS builder
WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY pyproject.toml README.md ./
COPY prism ./prism
# Build a wheel with the production extras (postgres + redis + metrics).
RUN pip install --upgrade pip build && pip wheel --wheel-dir /wheels ".[all]"

FROM python:3.14-slim AS runtime
LABEL org.opencontainers.image.title="Prism Gateway" \
      org.opencontainers.image.description="Open-source LLM gateway & observability plane" \
      org.opencontainers.image.source="https://github.com/Zshnreza/prism" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PRISM_LOG_JSON=true
WORKDIR /app

# Run as an unprivileged user.
RUN groupadd --system prism && useradd --system --gid prism --home /app prism

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl && rm -rf /wheels

USER prism
EXPOSE 8000

# Container-level healthcheck hits the liveness probe.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/healthz').status==200 else 1)"

CMD ["uvicorn", "prism.main:app", "--host", "0.0.0.0", "--port", "8000"]
