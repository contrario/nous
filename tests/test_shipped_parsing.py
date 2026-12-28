from pathlib import Path

import pytest
from lark.exceptions import UnexpectedInput

from codegen import check_undefined_names, generate_python
from codegen_js import generate_javascript
from nous_migrate_config import migrate_directory
from parser import parse_nous
from typechecker import typecheck_program
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", [
    "customer_service.nous", "noosphere_migrated.nous", "research_pipeline.nous",
    "stdlib/logger/main.nous", "stdlib/watcher/main.nous", "topology_test.nous",
])
def test_shipped_source(name):
    source = (ROOT / name).read_text(encoding="utf-8")
    program = parse_nous(source)
    if name.startswith("stdlib/"):
        program = parse_nous("world Test { heartbeat = 1s }\n" + source)
    assert not validate_program(program).errors
    assert not typecheck_program(program).errors
    py = generate_python(program)
    compile(py, name, "exec")
    assert not check_undefined_names(py, name, required=True)
    js = generate_javascript(program)
    if name == "noosphere_migrated.nous":
        assert len({s.name.casefold() for s in program.souls}) == 106
        assert [s.mind.model for s in program.souls] == [
            line.split()[1] for line in source.splitlines() if line.strip().startswith("mind:")
        ]
    elif name == "customer_service.nous":
        gene = program.souls[0].dna.genes[0]
        assert (gene.value, gene.range) == (-0.5, [-1.0, 0.0])
        assert "sentiment.score < -0.5" in py
    elif name == "topology_test.nous":
        assert "HEARTBEAT_SECONDS * 2" in py
        assert "HEARTBEAT_MS * 2" in js


def test_directory_collisions_and_version_precision(tmp_path, capsys):
    for suffix, version in (("yaml", "3.11"), ("toml", "3.10"), ("yml", "3.12")):
        separator = "=" if suffix == "toml" else ":"
        (tmp_path / f"worker.{suffix}").write_text(
            f'model {separator} "test-{version}-mini"\n', encoding="utf-8")
    out = tmp_path / "example.nous"
    migrate_directory(tmp_path, out)
    souls = parse_nous(out.read_text(encoding="utf-8")).souls
    assert [(s.name, s.mind.model) for s in souls] == [
        ("Worker", "test-3.10-mini"), ("Worker_2", "test-3.11-mini"),
        ("Worker_3", "test-3.12-mini"),
    ]
    assert capsys.readouterr().err.count("duplicate soul") == 2


@pytest.mark.parametrize("body", [
    "mind: test-3..5 @ Tier1", "heal { on timeout => sleep -1 cycle }",
    "heal { on timeout => sleep 1.5 cycle }", "instinct { let x = -unknown }",
])
def test_invalid_literals(body):
    with pytest.raises(UnexpectedInput):
        parse_nous("soul Sample { " + body + " }")
