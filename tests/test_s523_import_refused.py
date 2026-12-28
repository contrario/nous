"""S523: an import that a command does not follow is refused, not dropped."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from import_resolver import parse_project
from parser import parse_nous
from pricing import load_pricing
from smt_emit import EmitError, emit_smt
from validator import validate_program
from workspace import open_workspace

ROOT = Path(__file__).resolve().parent.parent
WORLD = "world W {\n    law CostCeiling = $1.00 per cycle\n    heartbeat = 1m\n}\n"
SOUL = """soul %s {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    instinct { %s }
    heal { on timeout => retry(2, exponential) }
}
"""
CALL = 'let r = sense http_get(url: "http://x")'
TOPOLOGY = 'topology {\n    a: "127.0.0.1" {\n        souls: [Src, Dst]\n    }\n}\n'
PAIR = (
    "message Note { n: int }\n"
    + SOUL % ("Src", "speak Note(n: 0)")
    + SOUL % ("Dst", "let x = listen Src::Note")
    + "nervous_system { Src -> Dst }\n"
)


def _codes(items: list) -> list[str]:
    return [item.code for item in items]


def _nous(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "cli.py"), *args],
        cwd=cwd, capture_output=True, text=True, timeout=120,
        env={**os.environ, "TMPDIR": str(cwd)},
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "lib.nous").write_text(SOUL % ("Extra", CALL))
    (tmp_path / "main.nous").write_text('import "lib.nous"\n' + WORLD + SOUL % ("A", CALL))
    (tmp_path / "plain.nous").write_text(WORLD + SOUL % ("A", CALL))
    return tmp_path


@pytest.mark.parametrize("line", ['import "lib.nous"', 'import "absent.nous"', "import router"])
def test_validation_refuses_an_import(line: str) -> None:
    result = validate_program(parse_nous(line + "\n" + WORLD + SOUL % ("A", CALL)))
    assert _codes(result.errors) == ["IMP001"]


@pytest.mark.parametrize("verb", ["validate", "compile", "run", "verify"])
def test_command_exit_code(project: Path, verb: str) -> None:
    refused = _nous(project, verb, "main.nous")
    assert refused.returncode == 1 and "IMP001" in refused.stdout + refused.stderr
    assert not (project / "main.py").exists()
    if verb != "verify":
        plain = _nous(project, verb, "plain.nous")
        assert plain.returncode == 0, plain.stdout + plain.stderr


def test_no_bound_is_emitted_over_an_import() -> None:
    program = parse_nous('import "lib.nous"\n' + WORLD + SOUL % ("A", CALL))
    with pytest.raises(EmitError, match="import"):
        emit_smt(program, load_pricing())


def test_resolved_program_keeps_every_part_of_the_main_file(project: Path) -> None:
    source = 'import "lib.nous"\n' + WORLD + PAIR + TOPOLOGY
    (project / "main.nous").write_text(source)
    result = parse_project(project / "main.nous")
    assert result.ok and not result.program.imports
    assert [soul.name for soul in result.program.souls] == ["Src", "Dst", "Extra"]
    assert result.program.topology == parse_nous(source).topology
    assert validate_program(result.program).ok


def test_an_imported_world_is_refused(project: Path) -> None:
    (project / "lib.nous").write_text(WORLD + SOUL % ("Extra", CALL))
    assert _codes(parse_project(project / "main.nous").errors) == ["IM006"]


@pytest.mark.parametrize("target,ok", [("lib.nous", True), ("absent.nous", False)])
def test_workspace_build(project: Path, target: str, ok: bool) -> None:
    (project / "plain.nous").unlink()
    (project / "main.nous").write_text(f'import "{target}"\n' + WORLD + SOUL % ("A", CALL))
    (project / "nous.toml").write_text('[package]\nname = "w"\nentry = "main.nous"\n')
    result = open_workspace(project).build()
    assert result.ok is ok, [str(e) for e in result.errors]
    if ok:
        assert [soul.name for soul in result.merged.souls] == ["A", "Extra"]


def test_topology_listener_warning() -> None:
    listening = validate_program(parse_nous(WORLD + PAIR + TOPOLOGY))
    assert listening.ok and _codes(listening.warnings).count("TP001") == 1
    assert "TP001" not in _codes(validate_program(parse_nous(WORLD + PAIR)).warnings)
