"""Domain models.

The public request/response schema is deliberately **OpenAI-compatible** so that
Prism is a drop-in base URL swap for the vast ecosystem of OpenAI SDK clients.
Internally we normalise everything to these types regardless of the upstream
provider, which keeps the routing/observability core provider-agnostic.
"""

from __future__ import annotations

import time
import uuid
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Provider(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    OLLAMA = "ollama"


class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str | None = None
    name: str | None = None
    tool_call_id: str | None = None


class ChatCompletionRequest(BaseModel):
    """OpenAI-compatible chat completion request."""

    model: str
    messages: list[Message]
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int | None = None
    stream: bool = False
    stop: str | list[str] | None = None
    user: str | None = None
    # Prism extensions (all optional, ignored by upstream providers):
    metadata: dict[str, Any] = Field(default_factory=dict)

    def cache_dimensions(self) -> dict[str, Any]:
        """Fields that make two requests semantically identical for caching."""
        return {
            "model": self.model,
            "messages": [m.model_dump(exclude_none=True) for m in self.messages],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
            "stop": self.stop,
        }


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class Choice(BaseModel):
    index: int = 0
    message: Message
    finish_reason: str | None = "stop"


class ChatCompletionResponse(BaseModel):
    """OpenAI-compatible chat completion response."""

    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4().hex[:24]}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: list[Choice]
    usage: Usage = Field(default_factory=Usage)
    # Prism observability annotations (prefixed to avoid clashing with OpenAI):
    prism_provider: Provider | None = None
    prism_cached: bool = False
    prism_cost_usd: float = 0.0
    prism_latency_ms: int = 0


class RouteDecision(BaseModel):
    """The outcome of resolving a model alias to a concrete provider target."""

    provider: Provider
    upstream_model: str
    fallbacks: list[tuple[Provider, str]] = Field(default_factory=list)


class ProviderResult(BaseModel):
    """Normalised result returned by every provider adapter."""

    content: str
    finish_reason: str | None = "stop"
    usage: Usage
    raw_model: str
