import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from behavioral_diff import BehavioralDiffResult, CostProjection, DiffItem, Severity

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github/scripts/pr_comment_generator.py"
SPEC = importlib.util.spec_from_file_location("diff_ci", SCRIPT)
ci = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ci)


def payload():
    return BehavioralDiffResult(
        items=[DiffItem("route", severity, "route changed") for severity in Severity],
        cost_projections=[CostProjection("Scout", 1.0, 2.0)],
        souls_modified=["Scout"],
    ).to_dict()


@pytest.mark.parametrize("flags", [[], ["--json"], ["--json", "--verdict"]])
def test_cli_contract(flags):
    output = subprocess.check_output(
        [sys.executable, "cli.py", "diff", "gate_alpha.nous", "gate_alpha.nous", *flags],
        cwd=ROOT, text=True,
    )
    if flags:
        data = json.loads(output)
        assert ("materiality" in data) == ("--verdict" in flags)
        assert data["items"] == []
        assert data["cost"]["old_total"] > 0
    else:
        assert "NOUS Behavioral Diff" in output


def test_actual_schema_and_counts():
    body, ok = ci.report([("p.nous", "M", json.dumps(payload()))])
    assert ok
    for value in ("1 critical", "1 warning", "1 info", "route changed", "Scout", "per cycle", "2.000000"):
        assert value in body
    assert "All Clear" not in body


@pytest.mark.parametrize("raw", [None, "", "text", "[]", "{}", "null", '{"items":[],"items":[]}',
                                 '{"status":"new_file"}', '{"findings":[]}', "NaN"])
def test_missing_or_invalid_is_incomplete(raw):
    body, ok = ci.report([("ok.nous", "M", json.dumps(payload())), ("bad.nous", "M", raw)])
    assert not ok and "Incomplete" in body and "bad.nous" in body
    assert "1 critical" in body and "All Clear" not in body


@pytest.mark.parametrize("field,value", [
    ("items", [{}]), ("items", [{"category":"x","message":"m","severity":"unknown"}]),
    ("items", None), ("cost", {}), ("souls_modified", "Scout"),
    ("messages_added", [True]), ("findings", []),
])
def test_malformed_contract(field, value):
    assert not ci.report([("x.nous", "M", json.dumps({**payload(), field:value}))])[1]


@pytest.mark.parametrize("value", [False, -1, float("inf"), float("nan"), 42, "1"])
def test_inconsistent_cost(value):
    data = payload()
    data["cost"]["old_total"] = value
    assert not ci.report([("x.nous", "M", json.dumps(data))])[1]


def test_inventory_only():
    body, ok = ci.report([("a.nous", "A", None), ("b.nous", "D", None)])
    assert ok and "0 compared" in body and "1 added" in body and "1 removed" in body
    assert "All Clear" not in body
    assert not ci.report([])[1]


def test_nonzero_even_with_json(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        return subprocess.CompletedProcess(args, 2, json.dumps(payload()), "diagnostic")
    monkeypatch.setattr(ci.subprocess, "run", fail)
    assert ci.compare(tmp_path / "old", tmp_path / "new") is None


def test_history(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    def commit():
        git("add", "-A")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
        return git("rev-parse", "HEAD")

    git("init", "-q")
    source = (ROOT / "gate_alpha.nous").read_bytes()
    (tmp_path / "a").mkdir()
    paths = ["a/b.nous", "a_b.nous", "bad.nous", "old.nous"]
    for path in paths:
        (tmp_path / path).write_bytes(source)
    base = commit()
    for path in paths[:2]:
        (tmp_path / path).write_bytes(source + b"\n")
    (tmp_path / paths[2]).write_text("invalid input")
    (tmp_path / paths[3]).unlink()
    for i in range(101):
        (tmp_path / f"new {i}.nous").write_bytes(source)
    head = commit()
    entries = list(ci.changes(tmp_path, base, head))
    assert len(entries) == 105
    body, ok = ci.report(entries)
    assert not ok and "2 compared" in body and "101 added" in body
    assert "bad.nous" in body and "1 removed" in body


def test_workflow():
    jobs = yaml.safe_load((ROOT / ".github/workflows/nous-diff.yml").read_text())["jobs"]
    assert jobs["nous-diff"]["permissions"] == {"contents":"read"}
    assert jobs["publish"]["permissions"] == {"pull-requests":"write"}
    assert "checkout" not in str(jobs["publish"])
    assert "|| true" not in str(jobs)


def test_duplicate_key_in_otherwise_valid_report():
    raw = json.dumps(payload())
    with pytest.raises(ValueError, match="Duplicate"):
        ci.decode('{"items": [],' + raw[1:])


def test_main_invalid_result_exits_nonzero(monkeypatch, tmp_path):
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setattr(sys, "argv", ["report", "base", "head"])
    monkeypatch.setattr(ci, "changes", lambda *_: [("p.nous", "M", "not JSON")])
    assert ci.main() == 1
    line, = output.read_text().splitlines()
    assert "Incomplete" in json.loads(line.removeprefix("report="))


def test_changed_paths_and_bound():
    entries = [("<tag>\n@user.nous", "A", None)] + [("x" * 200, "D", None)] * 300
    body, ok = ci.report(entries)
    assert ok and "@user" not in body and "<tag>" not in body
    assert "300 removed" in body and "omitted" in body and len(body) < 16100


def test_inventory_unsupported_type():
    body, ok = ci.report([("link.nous", "unsupported", None)])
    assert not ok and "1 failed" in body


def test_negative_delta_and_zero_cost():
    data = BehavioralDiffResult(cost_projections=[
        CostProjection("a", 1, 0), CostProjection("b", 0, 0.1)
    ]).to_dict()
    assert ci.decode(json.dumps(data)).to_dict() == data


def test_shell_syntax():
    import shutil
    if not shutil.which("bash") or sys.platform == "win32":
        pytest.skip("Bash syntax check needs a POSIX host")
    jobs = yaml.safe_load((ROOT / ".github/workflows/nous-diff.yml").read_text())["jobs"]
    subprocess.run(["bash", "-n"], input=jobs["publish"]["steps"][0]["run"], text=True, check=True)
