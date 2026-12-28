import json
import subprocess

import pytest

import regression_harness as harness


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "BASELINE_PATH", tmp_path / "manifest.json")
    return tmp_path


def test_repository_inventory():
    expected = json.loads(harness.BASELINE_PATH.read_text(encoding="utf-8"))
    actual = harness.collect_state()
    assert actual == expected
    assert all(v["skipped"] or v["hash"] for v in actual.values())


@pytest.mark.parametrize("change", ["add", "remove", "rename", "add_invalid"])
def test_inventory_drift_fails(repo, change, capsys):
    source = repo / "old.nous"
    source.write_text("world Test { heartbeat = 1s }", encoding="utf-8")
    assert harness.cmd_baseline() == 0
    assert harness.cmd_verify() == 0
    capsys.readouterr()
    new = repo / "new.nous"
    if change == "rename":
        source.rename(new)
    elif change == "remove":
        source.unlink()
    elif change == "add_invalid":
        new.write_text("world {", encoding="utf-8")
    else:
        new.write_bytes(source.read_bytes())
    assert harness.cmd_verify() == 1
    output = capsys.readouterr().out
    assert "RESULT: OK" not in output
    if change != "remove":
        assert "+ new.nous" in output
    if change in {"rename", "remove"}:
        assert "- old.nous" in output
    if change == "add_invalid":
        assert "NEW COMPILE ERRORS" in output


def test_git_inventory(repo):
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / ".gitignore").write_text("local*.nous\n", encoding="utf-8")
    for name in ("local.nous", "local-tracked.nous", "new file.nous", "gone.nous"):
        (repo / name).touch()
    subprocess.run(["git", "add", "-f", "local-tracked.nous", "gone.nous"], cwd=repo, check=True)
    (repo / "gone.nous").unlink()
    assert [p.name for p in harness.discover_nous_files()] == [
        "local-tracked.nous", "new file.nous",
    ]


def test_invalid_input_keeps_baseline(repo):
    path = repo / "file.nous"
    path.write_text("world Test { heartbeat = 1s }", encoding="utf-8")
    assert harness.cmd_baseline() == 0
    original = harness.BASELINE_PATH.read_bytes()
    path.write_text("world {", encoding="utf-8")
    assert harness.cmd_baseline() == 1
    assert harness.BASELINE_PATH.read_bytes() == original
    assert harness.cmd_verify() == 1
