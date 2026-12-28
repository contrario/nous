from pathlib import Path
import sys
from types import ModuleType

import pytest

from codegen import generate_python
from parser import parse_nous
from runtime import UnpriceableSoulModel, resolve_soul_price
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("dream_lucid_test", "dream_test", "immune_test", "kerberus", "mitosis_test")


def build(program, monkeypatch):
    module = ModuleType("priced_example")
    monkeypatch.setitem(sys.modules, module.__name__, module)
    exec(compile(generate_python(program), module.__name__, "exec"), vars(module))
    return module.build_runtime()


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_models_resolve_and_build(name, monkeypatch):
    program = parse_nous((ROOT / (name + ".nous")).read_text(encoding="utf-8"))
    assert validate_program(program).ok
    for soul in program.souls:
        assert resolve_soul_price(soul.mind.model).canonical
    runtime = build(program, monkeypatch)
    assert runtime.world_name == program.world.name
    assert runtime.cost_ceiling == 0.50


def test_unpriced_example_still_refused(monkeypatch):
    source = (ROOT / "dream_test.nous").read_text(encoding="utf-8")
    program = parse_nous(source)
    model = program.souls[0].mind.model
    source = source.replace("mind: " + model, "mind: missing-price-demo", 1)
    with pytest.raises(UnpriceableSoulModel) as refused:
        build(parse_nous(source), monkeypatch)
    assert refused.value.reason == "unpriceable"
    assert refused.value.model == "missing-price-demo"
