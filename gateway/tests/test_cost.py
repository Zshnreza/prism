"""Cost accounting is the product's trust anchor — it gets exhaustive tests."""

from __future__ import annotations

from prism.domain.models import Usage
from prism.domain.pricing import DEFAULT_PRICING, estimate_cost, is_priced, price_for


def test_known_model_cost_is_exact():
    # gpt-4o: $2.50/1M input, $10.00/1M output.
    usage = Usage(prompt_tokens=1_000_000, completion_tokens=1_000_000, total_tokens=2_000_000)
    assert estimate_cost("gpt-4o", usage) == 12.50


def test_partial_token_cost():
    usage = Usage(prompt_tokens=500, completion_tokens=250, total_tokens=750)
    # 500/1e6*2.5 + 250/1e6*10 = 0.00125 + 0.0025 = 0.00375
    assert estimate_cost("gpt-4o", usage) == 0.00375


def test_unknown_model_costs_zero_but_is_flagged():
    usage = Usage(prompt_tokens=1000, completion_tokens=1000, total_tokens=2000)
    assert estimate_cost("some-unlisted-model", usage) == 0.0
    assert is_priced("some-unlisted-model") is False


def test_wildcard_pricing_matches_ollama():
    assert price_for("ollama/llama3.1") is not None
    usage = Usage(prompt_tokens=10_000, completion_tokens=10_000, total_tokens=20_000)
    assert estimate_cost("ollama/llama3.1", usage) == 0.0  # local models are free at the gateway


def test_every_default_model_prices_without_error():
    usage = Usage(prompt_tokens=100, completion_tokens=100, total_tokens=200)
    for model in DEFAULT_PRICING:
        # wildcard keys are resolved via prefix, skip the literal '*' form
        if model.endswith("/*"):
            continue
        assert estimate_cost(model, usage) >= 0.0
