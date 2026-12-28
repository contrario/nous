#!/usr/bin/env python3
"""Phase C end-to-end test — nous replay CLI subcommands.

Generate a fresh Phase B log for each invocation.

Covers:
  * replay <log>               → summary (exit 0)
  * replay <log> --verify      → intact (exit 0)
  * replay <log> --verify      → broken (exit 2) on tampered log
  * replay <log> --diff <log>  → identical (exit 0)
  * replay A --diff B          → divergent (exit 3)
  * replay <log> --mutate src  → equivalent (exit 0)
  * replay <log> --mutate src  → divergent (exit 4)
  * replay <missing>           → I/O error (exit 1)
"""
# __phase_c_e2e_v1__
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # __s163_p5_repo_root_v1__
CLI = ROOT / "cli.py"
EQUIV_SRC = ROOT / "tests" / "test_replay_e2e.nous"

GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def green(msg: str) -> None:
    print(f"{GREEN}  ✓ {msg}{RESET}")


def red(msg: str) -> None:
    print(f"{RED}  ✗ {msg}{RESET}")


def step(msg: str) -> None:
    print(f"{YELLOW}[STEP] {msg}{RESET}")


def run_cli(*args: str) -> tuple[int, str, str]:
    """Run `python3 cli.py replay <args>` and capture exit/out/err."""
    proc = subprocess.run(
        [sys.executable, str(CLI), "replay", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def make_tampered(baseline: Path, tampered: Path) -> None:
    lines = baseline.read_text(encoding="utf-8").splitlines()
    if len(lines) < 6:
        raise RuntimeError("baseline log too short to tamper")
    d = json.loads(lines[5])
    d.setdefault("data", {})["tampered"] = True
    lines[5] = json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_divergent_source(divergent: Path) -> None:
    divergent.write_text('''world ReplayE2E {
    law cost_ceiling = $1.00 per cycle
    heartbeat = 10s
    replay {
        enabled: true
        mode: record
        store: jsonl
        path: "events.jsonl"
        fsync: every_event
        seed_base: 42
        capture: [sense, memory, clock, random]
    }
}

sense counter_tick {
    description: "tick"
    http_get: "http://unused.local/tick"
    timeout: 5
    returns: json
    cache_ttl: 0
}

sense extra_sense {
    description: "divergence"
    http_get: "http://unused.local/extra"
    timeout: 5
    returns: json
    cache_ttl: 0
}

soul Ticker {
    mind: deepseek-v4-flash @ Tier1
    senses: [counter_tick, extra_sense]
    memory {
        ticks: int = 0
        last_value: int = 0
    }
    instinct {
        let v = sense counter_tick()
        let x = sense extra_sense()
        remember ticks = ticks + 1
        remember last_value = ticks
    }
    heal {
        on api_error => retry(3, api_error)
    }
}
''', encoding="utf-8")


def assert_exit(label: str, got: int, expected: int, stdout: str, stderr: str) -> None:
    if got != expected:
        red(f"{label}: expected exit={expected}, got {got}")
        print(f"    stdout: {stdout[:200]}")
        print(f"    stderr: {stderr[:200]}")
        raise AssertionError(f"{label} exit code mismatch")
    green(f"{label} → exit={got}")


def main() -> int:
    from test_replay_e2e import run_scenario

    with tempfile.TemporaryDirectory(prefix="nous_c_") as temp:
        root = Path(temp)
        baseline = root / "events.jsonl"
        tampered = root / "tampered.jsonl"
        second = root / "second.jsonl"
        divergent = root / "divergent.nous"
        run_scenario(baseline)
        make_tampered(baseline, tampered)
        shutil.copy2(baseline, second)
        make_divergent_source(divergent)

        # 1. summary (default)
        step("summary (default)")
        rc, out, err = run_cli(str(baseline))
        assert_exit("summary", rc, 0, out, err)
        assert "total events:" in out, "summary output missing totals"
        assert "chain status:   intact" in out, "summary should show intact chain"
        green("summary prints totals + chain status")

        # 2. summary --json
        step("summary --json")
        rc, out, err = run_cli(str(baseline), "--json")
        assert_exit("summary --json", rc, 0, out, err)
        parsed = json.loads(out)
        assert parsed["chain_status"] == "intact"
        assert parsed["total_events"] > 0
        green("json summary structurally valid")

        # 3. verify intact
        step("verify intact log")
        rc, out, err = run_cli(str(baseline), "--verify")
        assert_exit("verify intact", rc, 0, out, err)

        # 4. verify broken
        step("verify tampered log")
        rc, out, err = run_cli(str(tampered), "--verify")
        assert_exit("verify tampered", rc, 2, out, err)
        assert "FAIL" in out
        green("verify catches tampering")

        # 5. verify --json on broken
        step("verify tampered --json")
        rc, out, err = run_cli(str(tampered), "--verify", "--json")
        assert_exit("verify tampered --json", rc, 2, out, err)
        parsed = json.loads(out)
        assert parsed["status"] == "broken"
        assert isinstance(parsed["first_bad_seq"], int)
        green("json reports first_bad_seq")

        # 6. diff identical
        step("diff identical logs")
        rc, out, err = run_cli(str(baseline), "--diff", str(second))
        assert_exit("diff identical", rc, 0, out, err)
        assert "IDENTICAL" in out

        # 7. diff divergent
        step("diff vs tampered")
        rc, out, err = run_cli(str(baseline), "--diff", str(tampered), "--deep")
        assert_exit("diff divergent", rc, 3, out, err)
        assert "divergences" in out

        # 8. mutate equivalent
        step("mutate with original source (expect EQUIVALENT)")
        rc, out, err = run_cli(str(baseline), "--mutate", str(EQUIV_SRC))
        assert_exit("mutate equivalent", rc, 0, out, err)
        assert "EQUIVALENT" in out

        # 9. mutate divergent
        step("mutate with divergent source (expect DIVERGENT)")
        rc, out, err = run_cli(str(baseline), "--mutate", str(divergent))
        assert_exit("mutate divergent", rc, 4, out, err)
        assert "DIVERGENT" in out

        # 10. missing file
        step("missing file")
        rc, out, err = run_cli(str(root / "missing.jsonl"), "--verify")
        assert_exit("missing file", rc, 1, out, err)

        print()
        print(f"{GREEN}================================================{RESET}")
        print(f"{GREEN}PHASE C E2E TEST — ALL GREEN{RESET}")
        print(f"{GREEN}================================================{RESET}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
