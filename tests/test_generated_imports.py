import ast
from pathlib import Path
import sys
from types import ModuleType

import pytest

from codegen import generate_python
from parser import parse_nous_file
from runtime import UnpriceableSoulModel, resolve_soul_price

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = {
    "dream_lucid_test": "dream_lucid_test.gen",
    "dream_test": "dream_test.gen",
    "immune_test": "immune_test",
    "kerberus": "kerberus",
    "metabolism_test": "metabolism_test",
    "mitosis_test": "mitosis_test",
    "mutation_test": "mutation_test_gen",
    "retire_test": "retire_test",
    "symbiosis_test": "symbiosis_test",
    "telemetry_test": "telemetry_test",
    "templates/trading_floor": "templates/trading_floor",
}


def generate(name):
    return generate_python(parse_nous_file(ROOT / (name + ".nous")))


@pytest.mark.parametrize("name", SNAPSHOTS)
def test_snapshot_matches_compiler(name, monkeypatch):
    source = generate(name)
    assert (ROOT / (SNAPSHOTS[name] + ".py")).read_bytes() == source.encode()
    mod = ModuleType("generated_example")
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    exec(compile(source, name, "exec"), vars(mod))
    program = parse_nous_file(ROOT / (name + ".nous"))
    for soul in program.souls:
        if soul.mind is None:
            continue
        try:
            resolve_soul_price(soul.mind.model)
        except UnpriceableSoulModel as expected:
            with pytest.raises(UnpriceableSoulModel) as refused:
                mod.build_runtime()
            assert refused.value.model == expected.model
            assert refused.value.reason == expected.reason
            return
    assert mod.build_runtime().world_name == mod.WORLD_NAME


@pytest.mark.parametrize("name", [
    *SNAPSHOTS, "signals", "gate_alpha", "stdlib/scheduler/main",
    "test_distributed", "test_replay", "test_emotions", "test_emotions_full",
])
def test_generated_imports(name):
    checker = pytest.importorskip("pyflakes.checker")
    messages = pytest.importorskip("pyflakes.messages")
    problems = checker.Checker(ast.parse(generate(name))).messages
    assert not [str(m) for m in problems if isinstance(
        m, (messages.UnusedImport, messages.UndefinedName, messages.UndefinedLocal)
    )]


def test_distributed_builder_omits_local_engines():
    program = parse_nous_file(ROOT / "templates/trading_floor.nous")
    distributed = parse_nous_file(ROOT / "test_distributed.nous")
    program = program.model_copy(update={"topology": distributed.topology})
    source = generate_python(program)
    compile(source, "distributed", "exec")
    modules = {n.module for n in ast.parse(source).body if isinstance(n, ast.ImportFrom)}
    assert "telemetry_engine" in modules
    assert not modules.intersection({"immune_engine", "mitosis_engine", "dream_engine"})


def test_clock_and_optional_are_per_program():
    scheduler = generate("stdlib/scheduler/main")
    gate = generate("gate_alpha")
    assert "import time\n" in scheduler and "time.time()" in scheduler
    assert "import time\n" not in gate
    assert "Optional[" in gate and "from typing import Any, Optional" in gate
    assert "Optional" not in scheduler
