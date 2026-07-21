"""Model pricing tables and cost math.

Prices are USD per 1M tokens and are intentionally kept in one auditable place.
They are a snapshot and can drift; deployments can override any entry via a
``pricing.override.json`` file mounted next to the service (see
:func:`load_overrides`). Keeping this as plain data — rather than scattered
constants — is what makes the observability numbers trustworthy.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from prism.domain.models import Usage


@dataclass(frozen=True)
class ModelPrice:
    """Per-1M-token pricing for a single model."""

    input_per_m: float
    output_per_m: float

    def cost(self, usage: Usage) -> float:
        return (
            usage.prompt_tokens / 1_000_000 * self.input_per_m
            + usage.completion_tokens / 1_000_000 * self.output_per_m
        )


# Snapshot as of the 1.0 release. Values are USD / 1M tokens.
DEFAULT_PRICING: dict[str, ModelPrice] = {
    # OpenAI
    "gpt-4o": ModelPrice(2.50, 10.00),
    "gpt-4o-mini": ModelPrice(0.15, 0.60),
    "gpt-4.1": ModelPrice(2.00, 8.00),
    "gpt-4.1-mini": ModelPrice(0.40, 1.60),
    "o3-mini": ModelPrice(1.10, 4.40),
    # Anthropic
    "claude-3-5-sonnet": ModelPrice(3.00, 15.00),
    "claude-3-5-haiku": ModelPrice(0.80, 4.00),
    "claude-3-opus": ModelPrice(15.00, 75.00),
    # Google
    "gemini-1.5-pro": ModelPrice(1.25, 5.00),
    "gemini-1.5-flash": ModelPrice(0.075, 0.30),
    # Local (self-hosted) — electricity only, treated as free at the gateway.
    "ollama/*": ModelPrice(0.0, 0.0),
}

_pricing: dict[str, ModelPrice] = dict(DEFAULT_PRICING)


def load_overrides(path: str | None = None) -> None:
    """Merge a JSON override file into the pricing table, if present.

    File shape: ``{"gpt-4o": {"input_per_m": 2.5, "output_per_m": 10.0}, ...}``
    """
    path = path or os.getenv("PRISM_PRICING_OVERRIDES", "pricing.override.json")
    if not path or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    for model, price in data.items():
        _pricing[model] = ModelPrice(float(price["input_per_m"]), float(price["output_per_m"]))


def price_for(model: str) -> ModelPrice | None:
    """Resolve a model name to its price, honouring ``prefix/*`` wildcards."""
    if model in _pricing:
        return _pricing[model]
    # Longest-prefix wildcard match (e.g. "ollama/llama3" -> "ollama/*").
    best: ModelPrice | None = None
    best_len = -1
    for key, price in _pricing.items():
        if key.endswith("/*"):
            prefix = key[:-1]  # keep trailing slash
            if model.startswith(prefix) and len(prefix) > best_len:
                best, best_len = price, len(prefix)
    return best


def estimate_cost(model: str, usage: Usage) -> float:
    """Return the USD cost for a completion, or 0.0 if the model is unknown.

    Unknown models cost 0 rather than raising: an unpriced model must never
    take down a request. The dashboard surfaces "unpriced" models separately so
    the gap is visible instead of silently wrong.
    """
    price = price_for(model)
    return round(price.cost(usage), 8) if price else 0.0


def is_priced(model: str) -> bool:
    return price_for(model) is not None
