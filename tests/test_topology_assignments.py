from pathlib import Path
import sys
from types import ModuleType

from lark.exceptions import VisitError
import pytest

from codegen import generate_python
from parser import parse_nous, parse_nous_file
from validator import validate_program
from verifier import verify_program

ROOT = Path(__file__).resolve().parents[1]


def topology(value):
    return parse_nous('topology { node: "localhost" { souls: ' + value + ' } }').topology


@pytest.mark.parametrize("value,names", [
    ("Scout", ["Scout"]),
    ("[Scout]", ["Scout"]),
    ("[A, B]", ["A", "B"]),
    ("Δέκτης", ["Δέκτης"]),
    ("[]", []),
])
def test_assignments(value, names):
    assert topology(value).servers[0].souls == names


@pytest.mark.parametrize("value", [
    "1", "true", "a.b", "f()", "[A, 2]", "[[A]]", "A souls: B",
])
def test_malformed_assignments_are_not_silently_discarded(value):
    with pytest.raises(VisitError, match="souls"):
        topology(value)


def test_duplicate_placement_is_visible_to_verifier():
    program = parse_nous('topology { a: "localhost" { souls: Scout } b: "localhost" { souls: Scout } }')
    program.souls = parse_nous_file(ROOT / "test_deploy_topology.nous").souls
    assert "VT003" in {e.code for e in verify_program(program).errors}


def test_deploy_scout_placement(monkeypatch):
    program = parse_nous_file(ROOT / "test_deploy_topology.nous")
    assert validate_program(program).ok
    assert not [e for e in verify_program(program).items
                if e.category == "topology" and e.severity in {"ERROR", "WARNING"}]
    mod = ModuleType("test_topology_host")
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    exec(compile(generate_python(program), "generated", "exec"), vars(mod))
    assert mod.ENTRYPOINT_SOULS == ["Scout"]
    assert mod.ROUTES == []
    for node, expected in [("primary", ["Scout"]), ("secondary", [])]:
        rt = mod.build_runtime(node)
        assert [runner.name for runner in rt._runners] == expected


def test_unmarked_self_route_still_rejected():
    source = (ROOT / "test_deploy_topology.nous").read_text()
    program = parse_nous(source + "\nnervous_system { Scout -> Scout }\n")
    assert "N003" in {e.code for e in validate_program(program).errors}


def test_distributed_negative_fixture_preserves_analyzer_diagnostic():
    program = parse_nous_file(ROOT / "test_distributed.nous")
    errors = validate_program(program).errors
    assert [e.code for e in errors] == ["S003"]
    assert "Analyzer" in errors[0].message
