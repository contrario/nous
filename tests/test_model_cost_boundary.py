import asyncio
import math
from datetime import date

import pytest

import runtime
from pricing import PricingTable
from runtime import CostTracker, estimate_call_cost


@pytest.mark.parametrize("price_in,price_out,multiplier,amount", [
    ("2", "12", "1", 0.0034),
    ("0.30", "1.20", "1", 0.00039),
    ("1", "5", "1", 0.0015),
    ("1", "5", "2", 0.0025),
])
def test_model_cost_at_exact_ceiling(monkeypatch, price_in, price_out, multiplier, amount):
    model = "test-priced"
    table = PricingTable.model_validate({
        "_schema_version": "2.0",
        "_currency": "USD",
        "models": {model: {
            "provider": "test",
            "pricing_model": "per_token",
            "input_per_1m": price_in,
            "output_per_1m": price_out,
            "reasoning_token_multiplier": multiplier,
            "verified_date": date.today(),
        }},
    })
    monkeypatch.setattr(runtime, "_RUNTIME_PRICING", table)

    async def allowed(ceiling):
        return await CostTracker(ceiling).pre_check("Probe", 500, 200, "Tier2", model)

    assert asyncio.run(allowed(amount))
    assert not asyncio.run(allowed(math.nextafter(amount, 0.0)))
    assert estimate_call_cost(500, 200, "Tier2", model) == amount
