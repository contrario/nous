import asyncio
import shlex
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

import bridge
import cli
import cli_prices
import self_compiler
from ast_nodes import NousProgram
from test_cli_prices_upgrade import V1_BASIC, _make_args

pytestmark = pytest.mark.offline
ROOT = Path(__file__).resolve().parents[1]


def test_bridge_commands_use_analyzed_path(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(bridge.NoosphereBridge, "_scan_noosphere", lambda self: None)
    source = tmp_path / "custom 'input' $flag.nous"
    source.write_bytes((ROOT / "compiler.nous").read_bytes())
    assert cli.cmd_bridge(SimpleNamespace(file=str(source))) == 0
    commands = [shlex.split(line) for line in capsys.readouterr().out.splitlines()
                if line.startswith("  nous ")]
    assert [c[1] for c in commands] == ["compile", "run", "evolve"]
    assert all(c[2] == str(source) for c in commands)
    assert all("gate_alpha" not in str(c) for c in commands)


def test_bridge_without_path_does_not_invent_commands(monkeypatch):
    monkeypatch.setattr(bridge.NoosphereBridge, "_scan_noosphere", lambda self: None)
    report = bridge.NoosphereBridge(NousProgram()).analyze()
    assert "Integration Commands" not in report and "gate_alpha" not in report


def test_compiler_reports_selected_path(tmp_path, capsys):
    source = tmp_path / "custom.nous"
    source.write_bytes((ROOT / "compiler.nous").read_bytes())
    result = asyncio.run(self_compiler.run_self_compile(
        [], output_dir=str(tmp_path), compiler_nous=str(source)))
    assert result["ok"]
    assert f"Parsing {source}" in capsys.readouterr().out


@pytest.mark.parametrize("header", ["_schema_version = '1.0'", '"_schema_version" = "1.0"'])
def test_upgrade_writes_actual_version(tmp_path, header):
    source = tmp_path / "prices.toml"
    source.write_text(V1_BASIC.replace('_schema_version = "1.0"', header))
    assert cli_prices.cmd_prices_upgrade(_make_args(source, in_place=True)) == 0
    assert tomllib.loads(source.read_text())["_schema_version"] == "2.0"


def test_upgrade_does_not_rewrite_note_content(tmp_path):
    source = tmp_path / "prices.toml"
    original = V1_BASIC + 'notes = """Example:\ninput_per_1m_usd = 99\n"""\n'
    source.write_text(original)
    rc = cli_prices.cmd_prices_upgrade(_make_args(source, in_place=True))
    assert rc == 2
    assert source.read_text() == original


def test_upgrade_rejects_unconverted_output_before_write(tmp_path, capsys, monkeypatch):
    source = tmp_path / "prices.toml"
    source.write_text(V1_BASIC)
    counts = dict.fromkeys(cli_prices._V1_TO_V2_FIELD_RENAMES, 0)
    monkeypatch.setattr(cli_prices, "_migrate_v1_text", lambda text: (text, counts, True))
    assert cli_prices.cmd_prices_upgrade(_make_args(source, in_place=True)) == 2
    assert "OK: migrated" not in capsys.readouterr().out
    assert source.read_text() == V1_BASIC


def test_free_price_does_not_imply_local_deployment(tmp_path, capsys):
    source = tmp_path / "prices.toml"
    source.write_text('_schema_version = "2.0"\n[models.demo]\nprovider = "hosted"\npricing_model = "free"\n')
    assert cli_prices.cmd_prices_verify(SimpleNamespace(prices=str(source), model="demo")) == 0
    report = capsys.readouterr().out
    assert "$0" in report and "local/open-weights" not in report


def test_upgrade_preserves_existing_output_on_content_change(tmp_path):
    source = tmp_path / "prices.toml"
    output = tmp_path / "existing.toml"
    source.write_text(V1_BASIC + 'notes = """Example:\nhourly_cost_usd = 9\n"""\n')
    output.write_text("original")
    rc = cli_prices.cmd_prices_upgrade(_make_args(source, output=output, force=True))
    assert rc == 2
    assert output.read_text() == "original"
