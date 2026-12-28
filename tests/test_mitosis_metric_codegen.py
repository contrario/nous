from pathlib import Path
import sys
from types import ModuleType

import pytest

from codegen import generate_python
from parser import parse_nous

ROOT = Path(__file__).resolve().parents[1]


def fixture(name, monkeypatch, edits=()):
    source = (ROOT / (name + ".nous")).read_text(encoding="utf-8")
    for old, new in edits:
        assert old in source
        source = source.replace(old, new, 1)
    module = ModuleType("trigger_example")
    monkeypatch.setitem(sys.modules, module.__name__, module)
    exec(compile(generate_python(parse_nous(source)), name, "exec"), vars(module))
    return module


@pytest.mark.parametrize("name,soul,field,limit", [
    ("mitosis_test", "Scanner", "scan_count", 50),
    ("retire_test", "Scanner", "scan_count", 50),
    ("retire_test", "Analyzer", "analysis_count", 100),
    ("telemetry_test", "Scanner", "scan_count", 100),
])
def test_memory_threshold(name, soul, field, limit, monkeypatch):
    cls = getattr(fixture(name, monkeypatch), "Soul_" + soul)
    obj = cls(None)
    setattr(obj, field, limit)
    assert obj._mitosis_check() is False
    setattr(obj, field, limit + 1)
    assert obj._mitosis_check() is True


def test_overlapping_identifiers_and_retirement(monkeypatch):
    mod = fixture("retire_test", monkeypatch, [
        ("total_urls: int", "scan_count_total: int"),
        ("queue_depth > 10", "scan_count_total > 10"),
        ("queue_depth < 3", "scan_count_total < 3"),
    ])
    obj = mod.Soul_Scanner(None)
    obj.cycle_count = 11
    obj.scan_count_total = 2
    assert obj._retire_check() is True
    obj.scan_count_total = 11
    assert obj._mitosis_check() is True
    assert obj._retire_check() is False


def test_metric_name_in_string_literal(monkeypatch):
    mod = fixture("retire_test", monkeypatch, [
        ("total_urls: int = 0", 'status: string = "idle"'),
        ("scan_count > 50", 'status == "scan_count"'),
    ])
    obj = mod.Soul_Scanner(None)
    assert obj._mitosis_check() is False
    obj.status = "scan_count"
    assert obj._mitosis_check() is True


def test_listener_queue_depth(monkeypatch):
    obj = fixture("mitosis_test", monkeypatch).Soul_Analyzer(None)
    assert obj._mitosis_check({"queue_depth": 5}) is False
    assert obj._mitosis_check({"queue_depth": 6}) is True
