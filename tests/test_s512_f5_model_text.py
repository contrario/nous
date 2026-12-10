"""S512 F5: a model name keeps its text. The INT parts of a model name
with a leading zero (gpt-4o-2024-08-06) were turned into int before the
parts were joined, so the parsed name lost its zeros (gpt-4o-2024-8-6)
and its price lookup and provider call named a model that is not the
declared one. __s512_f5_model_text_v1__"""
import tomllib

import pytest

import pricing
from parser import parse_nous

ZERO_LED = ["gpt-4o-2024-08-06", "gpt-4o-mini-2024-07-18",
            "o3-2025-04-16", "gpt-5-2025-08-07", "deepseek-r1-0528",
            "model-007"]
PLAIN = ["claude-sonnet-4-5", "gpt-4o", "gpt-5-mini", "claude-opus-4-7",
         "deepseek-v4-flash", "llama-3-3-70b-local"]


def _soul(model, extra=""):
    src = ("world W {\n  cost_cap: 1.0 USD\n}\n"
           "soul s {\n  mind: %s @ Tier1\n%s}\n" % (model, extra))
    return parse_nous(src).souls[0]


@pytest.mark.parametrize("model", ZERO_LED)
def test_f01_zero_led_part_keeps_its_text(model):
    assert _soul(model).mind.model == model


@pytest.mark.parametrize("model", PLAIN)
def test_f02_names_without_zero_led_parts_unchanged(model):
    assert _soul(model).mind.model == model


def test_f03_dream_mind_keeps_its_text():
    s = _soul("gpt-4o", "  dream_system {\n"
                        "    dream_mind: gpt-4o-2024-08-06 @ Tier1\n  }\n")
    assert s.dream_system.dream_mind.model == "gpt-4o-2024-08-06"


def test_f04_int_name_part_keeps_its_zero():
    assert _soul("x-05o").mind.model == "x-05o"


def test_f05_other_int_literals_stay_int():
    src = ("world W {\n  cost_cap: 1.0 USD\n  max_ticks: 007\n}\n"
           "soul s {\n  mind: gpt-4o-2024-08-06 @ Tier1\n"
           "  tokens: input = 0100 output = 5\n}\n")
    p = parse_nous(src)
    assert p.world.max_ticks == 7 and type(p.world.max_ticks) is int
    t = p.souls[0].tokens
    assert (t.input, t.output) == (100, 5)
    assert type(t.input) is int and type(t.output) is int


TABLE = """\
_schema_version = "2.0"
_currency = "USD"
[models."gpt-4o-2024-08-06"]
provider = "test"
pricing_model = "per_token"
input_per_1m = "2.50"
output_per_1m = "10.00"
reasoning_token_multiplier = "1.0"
verified_date = "2026-11-01"
"""


def test_f06_a_table_keyed_by_the_declared_name_resolves():
    table = pricing.PricingTable.model_validate(tomllib.loads(TABLE))
    name, entry = table.resolve(_soul("gpt-4o-2024-08-06").mind.model)
    assert name == "gpt-4o-2024-08-06"
    assert str(entry.output_per_1m) == "10.00"
