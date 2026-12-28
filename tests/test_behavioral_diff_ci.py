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
        [sys.executable, "cli.py", "diff", "immune_test.nous", "immune_test.nous", *flags],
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


@pytest.mark.parametrize("old_bad,new_bad,reason", [
    (True, False, "baseline syntax invalid"),
    (False, True, "candidate syntax invalid"),
    (True, True, "both revisions have invalid syntax"),
])
def test_syntax_diagnostic(tmp_path, old_bad, new_bad, reason):
    pytest.importorskip("pyflakes.api")
    old, new = tmp_path / "old.nous", tmp_path / "new.nous"
    valid = (ROOT / "gate_alpha.nous").read_bytes()
    old.write_bytes(b"invalid input" if old_bad else valid)
    new.write_bytes(b"invalid input" if new_bad else valid)
    outcome = ci.diagnose(old, new)
    body, ok = ci.report([("p.nous", "M", outcome)])
    assert not ok and "Incomplete" in body and reason in body
    assert "0 compared" in body and "1 failed" in body
    assert ("candidate static checks passed" in body) == (old_bad and not new_bad)


def test_failed_validation_not_a_repair(tmp_path):
    old = tmp_path / "old.nous"
    old.write_text("invalid input")
    result = ci.diagnose(old, ROOT / "test_distributed.nous")
    body, ok = ci.report([("p.nous", "M", result)])
    assert not ok and "candidate validation failed" in body
    assert "candidate static checks passed" not in body


def test_valid_sources_do_not_explain_tool_failure():
    path = ROOT / "gate_alpha.nous"
    assert ci.diagnose(path, path) is None


@pytest.mark.parametrize("failure", ["timeout", "garbage", "nonzero"])
def test_failed_diagnostic_is_not_a_repair(monkeypatch, failure):
    def broken(*args, **kwargs):
        if failure == "timeout":
            raise subprocess.TimeoutExpired("probe", 1)
        return subprocess.CompletedProcess(args, int(failure == "nonzero"),
                                           "garbage" if failure == "garbage" else "REPAIRED", "")
    monkeypatch.setattr(ci.subprocess, "run", broken)
    assert ci.diagnose("a", "b") is None


def test_mixed_coverage_stays_incomplete():
    body, ok = ci.report([("a.nous", "M", json.dumps(payload())),
                          ("b.nous", "M", ci.Diagnostic.REPAIRED)])
    assert not ok and "1 compared" in body and "1 failed" in body
    assert "1 critical" in body and "candidate static checks passed" in body
    assert "no semantic comparison" in body


def program(model="deepseek-flash", tier="Tier1"):
    from parser import parse_nous
    return parse_nous(f"""world Demo {{
    law CostCeiling = $0.10 per cycle
    heartbeat = 5m
}}
soul Scout {{
    mind: {model} @ {tier}
    senses: [gate_alpha_scan]
    memory {{
    }}
}}
""")


def test_same_tier_model_change_uses_reasoning_multiplier():
    from behavioral_diff import behavioral_diff
    result = behavioral_diff(program(), program("deepseek-r1"))
    assert result.total_old_cost == pytest.approx(0.00039)
    assert result.total_new_cost == pytest.approx(0.002475)
    assert result.has_critical


def test_tier_alone_does_not_change_explicit_price():
    from behavioral_diff import behavioral_diff
    result = behavioral_diff(program(), program(tier="Cerebras"))
    assert result.to_dict()["cost"]["delta"] == 0
    assert result.has_warnings and not result.has_critical


@pytest.mark.parametrize("side", ["old", "new"])
def test_missing_price_is_not_zero_or_a_tier_estimate(side):
    from behavioral_diff import behavioral_diff, classify_materiality, format_diff
    from nous_api_server import _transform_diff_for_ide
    pair = [program("llama-8b"), program()]
    if side == "new":
        pair.reverse()
    result = behavioral_diff(*pair)
    data = result.to_dict()
    assert data["cost"][side + "_total"] is None
    assert data["cost"]["delta"] is None
    assert data["cost"]["per_soul"][0]["delta_pct"] is None
    assert result.has_warnings and not result.has_critical
    assert "unavailable" in format_diff(result, "a", "b")
    verdict = classify_materiality(result)
    assert verdict["verdict"] == "indeterminate"
    assert verdict["cost_delta_pct"] is None
    ide = _transform_diff_for_ide(data, *pair)
    suffix = "before" if side == "old" else "after"
    assert ide["cost"]["monthly_" + suffix] is None
    body, ok = ci.report([("p.nous", "M", json.dumps(data))])
    assert not ok and "unavailable" in body and "0.000390" in body
    data["items"] = []
    with pytest.raises(ValueError):
        ci.decode(json.dumps(data))


def test_gate_alpha_unknown_models_do_not_produce_a_minor_verdict():
    from behavioral_diff import diff_files
    path = str(ROOT / "gate_alpha.nous")
    report = json.loads(diff_files(path, path, output_json=True, verdict=True))
    assert report["cost"]["delta"] is None
    assert report["materiality"]["verdict"] == "indeterminate"
    assert "unavailable" in diff_files(path, path, verdict=True)


def test_unknown_baseline_does_not_hide_ceiling_violation():
    from behavioral_diff import behavioral_diff, classify_materiality
    old = program("llama-8b")
    from parser import parse_nous
    new = parse_nous((ROOT / "immune_test.nous").read_text().replace("$0.50", "$0.0001"))
    result = behavioral_diff(old, new)
    assert result.total_new_cost == pytest.approx(0.00528)
    assert any("exceeds ceiling" in item.message for item in result.items)
    assert classify_materiality(result)["verdict"] == "material"


@pytest.mark.parametrize("threshold", ["nan", "inf", "-inf"])
def test_diff_rejects_nonfinite_materiality_threshold(threshold):
    proc = subprocess.run(
        [sys.executable, "cli.py", "diff", "immune_test.nous", "immune_test.nous",
         "--json", "--verdict", "--threshold-pct=" + threshold],
        cwd=ROOT, text=True, capture_output=True,
    )
    assert proc.returncode != 0 and not proc.stdout
    assert "finite" in proc.stderr and "Traceback" not in proc.stderr
