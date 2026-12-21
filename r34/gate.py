import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

INPUT = Path(__file__).resolve().parent / "input"
PINS = {
    "R8_32.patch": "44195ddaa5e889ab8063efed58b0c8386dc241763e69364782e8bc59b39f07f5",
    "deps.txt": "0c670f57010c6a4de4555ec34768197e97c9d75355bad9c666f322ee23e4f24f",
    "tags.txt": "6f15913a806ca5a1d04a3e5b4baa43bd29d7e30a266815a1d6582fd1575124c4",
    "target.json": "44dd8a14b0db89548e4abdeed8717a72cfc4b5feb39ca3acca7bbfb34816b820",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def target():
    for name, pin in PINS.items():
        require(hashlib.sha256((INPUT / name).read_bytes()).hexdigest() == pin, name)
    return json.loads((INPUT / "target.json").read_text())


def parse(path):
    root = ET.parse(path).getroot()
    require(root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite", "suite")
    suite = root[0]
    states = {}
    for case in suite:
        require(case.tag == "testcase", "unsupported suite entry")
        name = case.attrib["classname"] + "::" + case.attrib["name"]
        require(name not in states, "duplicate " + name)
        require(len(case) <= 1, "multiple results " + name)
        state, reason = "passed", ""
        if len(case):
            state = case[0].tag
            require(state in ("failure", "error", "skipped"), "unknown outcome")
            reason = case[0].get("message", "").split("\n")[0]
            if state == "skipped":
                require(case[0].get("type") == "pytest.skip", "unexpected skip type")
        states[name] = (state, reason)
    counts = Counter(s for s, _ in states.values())
    for key, n in {"tests": len(states), "failures": counts["failure"],
                   "errors": counts["error"], "skipped": counts["skipped"]}.items():
        require(int(suite.attrib[key]) == n, "inconsistent " + key)
    return states


def assess(side, xml, lint, pytest_exit, lint_exit):
    spec = target()
    states = parse(xml)
    counts = Counter(s for s, _ in states.values())
    skip = {i: r for i, (s, r) in states.items() if s == "skipped"}
    passed = {i for i, (s, _) in states.items() if s == "passed"}
    ids = hashlib.sha256("\n".join(sorted(states)).encode()).hexdigest()
    pending = sorted(set(spec["recovery"]) - passed)
    missing = sorted(set(spec["new"]) - passed) if side == "patched" else []
    content = Path(lint).read_text()
    checks = {
        "test_ids": ids == spec[side],
        "counts": counts == {"passed": {"base": 5718, "patched": 5726}[side], "skipped": 13},
        "skip_ids_and_reasons": skip == spec["skips"],
        "all_22_recovered": not pending,
        "new_tests": not missing if side == "patched" else not set(spec["new"]) & states.keys(),
        "pytest_exit": pytest_exit == 0,
        "claim_lint": lint_exit == 0 and
            re.findall(r"^scanned:\s*(\d+) files$", content, re.M) == ["414"] and
            re.findall(r"^.*violation\(s\).*$", content, re.M) ==
            ["0 violation(s), 0 allowlisted, 0 stale allowlist entr(ies)"],
    }
    return {"ok": all(checks.values()), "checks": checks, "counts": dict(counts),
            "pytest_exit": pytest_exit, "lint_exit": lint_exit, "ids_sha256": ids,
            "pending": pending, "missing_new_passes": missing,
            "unexpected_skips": sorted(set(skip.items()) - set(spec["skips"].items())),
            "failures": sorted(k for k, (s, _) in states.items() if s in {"failure", "error"})}
