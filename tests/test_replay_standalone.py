import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize(("script", "marker"), [
    ("test_replay_e2e.py", "PHASE B E2E TEST — ALL GREEN"),
    ("test_replay_phase_c.py", "PHASE C E2E TEST — ALL GREEN"),
    ("test_replay_phase_d.py", "PHASE D E2E — ALL GREEN (6/6)"),
])
def test_replay_script(tmp_path, script, marker):
    scratch = tmp_path / "private logs"
    scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch), TEMP=str(scratch), TMP=str(scratch),
               PYTHONIOENCODING="utf-8", PYTHONOPTIMIZE="0")
    result = subprocess.run(
        [sys.executable, "-B", str(HERE / script)], cwd=tmp_path, env=env,
        capture_output=True, encoding="utf-8", timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert marker in result.stdout
    assert not list(scratch.iterdir())


@pytest.mark.usefixtures("reject_generated_module")
def test_mutate_uses_no_python_file(tmp_path):
    from argparse import Namespace

    from replay_cli import cmd_replay_mutate
    from replay_store import EventStore

    log = tmp_path / "events.jsonl"
    with EventStore.open(log, mode="record"):
        pass
    args = Namespace(log=log, mutate=HERE / "test_replay_e2e.nous", json=True)
    assert cmd_replay_mutate(args) == 0
