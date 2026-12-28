import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

import noesis_cli_noesis
import nous_migrate_config
import self_compiler

pytestmark = pytest.mark.offline
SOURCE = Path(__file__).resolve().parents[1] / "compiler.nous"


def test_failed_write_does_not_hide_later_success(tmp_path):
    blocked = tmp_path / "blocked.nous"
    blocked.write_bytes(SOURCE.read_bytes())
    conflict = tmp_path / "blocked_selfcompiled.py"
    conflict.mkdir()
    result = asyncio.run(self_compiler.run_self_compile(
        [str(blocked), str(SOURCE)], output_dir=str(tmp_path)))
    assert not result["ok"]
    assert (result["successes"], result["failures"]) == (1, 1)
    failure, success = result["files"]
    assert failure["stage"] == "write" and not failure["ok"]
    assert "output_path" not in failure and conflict.is_dir()
    assert success["ok"] and Path(success["output_path"]).stat().st_size > 0


def test_cli_returns_failure_for_unwritable_js_output(tmp_path):
    (tmp_path / "compiler_selfcompiled.mjs").mkdir()
    assert self_compiler.cmd_self_compile([str(SOURCE), "--target", "js", "-o", str(tmp_path)]) == 1


@pytest.mark.parametrize("reply", [None, "invalid", "[]", {}, {"ok": 1}, {"ok": "false"},
                                   {"ok": False, "error": "quota"}, OSError("disk full")])
def test_bad_writer_reply(tmp_path, reply):
    async def stage(**kwargs):
        return {"ok": True, "code": "pass"}

    async def write(**kwargs):
        if isinstance(reply, OSError):
            raise reply
        return reply

    result = asyncio.run(self_compiler._compile_single(
        SOURCE, "python", tmp_path, stage, stage, stage, stage, write))
    assert result["ok"] is False and result["stage"] == "write"
    assert "output_path" not in result
    if isinstance(reply, dict) and "error" in reply:
        assert reply["error"] in result["error"]


def test_migration_reports_only_explicit_unmapped_fields(capsys):
    plain = nous_migrate_config.config_to_soul({}, "agent")
    assert "not migrated" not in capsys.readouterr().err
    config = {"max_cost": 0, "max_steps": 0, "_genesis": {"genome_version": "PRIVATE"}}
    assert nous_migrate_config.config_to_soul(config, "agent") == plain
    warnings = capsys.readouterr().err
    for name in ("max_cost", "max_steps", "_genesis.genome_version"):
        assert name in warnings
    assert "not migrated" in warnings and "PRIVATE" not in warnings


def test_topics_sequence_does_not_require_mapping(monkeypatch, capsys):
    engine = SimpleNamespace(discover_topics=lambda: ["one", "two"])
    monkeypatch.setattr(noesis_cli_noesis, "_load_engine", lambda path: engine)
    assert noesis_cli_noesis.cmd_noesis_topics(SimpleNamespace(lattice="unused")) == 0
    assert "2 total" in capsys.readouterr().out
