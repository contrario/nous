#!/usr/bin/env python3
"""regression_harness.py — byte-exact codegen regression guard.

Gatekeeper for every Phase B codegen patch. Computes SHA256 of the
generated Python for every .nous file in the repo and compares against
a stored baseline.

Every input is compiled, including programs with replay blocks.

Commands:
    baseline  — write current state as the new baseline
    verify    — compare current vs baseline, exit 1 on any diff
    list      — print discovered files + current hashes
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
BASELINE_PATH = ROOT / "tests" / "regression_baseline.json"

EXCLUDE_DIRS = {".git", "__pycache__", "dist", "build", "node_modules",
                "venv", ".venv", "site-packages"}


def discover_nous_files() -> list[Path]:
    """Include tracked and visible untracked inputs, or scan a source archive."""
    if (ROOT / ".git").exists():
        raw = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
             "--", "*.nous"], cwd=ROOT,
        )
        paths = {ROOT / os.fsdecode(name) for name in raw.split(b"\0") if name}
    else:
        paths = set(ROOT.rglob("*.nous"))
    out = [p for p in paths if p.is_file()
           and EXCLUDE_DIRS.isdisjoint(p.relative_to(ROOT).parts)]
    out.sort(key=lambda p: p.relative_to(ROOT).as_posix())
    return out


def _compile_entry(path: Path) -> dict[str, Any]:
    has_replay = False
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from parser import parse_nous_file  # type: ignore
        from codegen import NousCodeGen  # type: ignore

        program = parse_nous_file(path)
        has_replay = program.world is not None and program.world.replay is not None
        gen = NousCodeGen(program)
        out = gen.generate()
        h = hashlib.sha256(out.encode("utf-8")).hexdigest()
        error = None
    except Exception:
        h = None
        error = traceback.format_exc(limit=5)
    return {"hash": h, "error": error, "skipped": False, "replay_block": has_replay}


def compile_one(path: Path) -> tuple[str, str | None]:
    entry = _compile_entry(path)
    return entry["hash"] or "", entry["error"]


def collect_state() -> dict[str, Any]:
    return {p.relative_to(ROOT).as_posix(): _compile_entry(p) for p in discover_nous_files()}


def cmd_baseline() -> int:
    manifest = collect_state()
    failures = [name for name, info in manifest.items() if info["error"] is not None]
    if failures:
        for name in failures:
            print(f"Cannot baseline {name}\n{manifest[name]['error']}", file=sys.stderr)
        return 1
    BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
    BASELINE_PATH.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False),
        encoding="utf-8",
    )
    compiled = len(manifest)
    replay = sum(1 for v in manifest.values() if v["replay_block"])
    print(f"baseline written: {BASELINE_PATH}")
    print(f"  compiled OK: {compiled}")
    print(f"  including replay: {replay}")
    return 0


def cmd_verify() -> int:
    if not BASELINE_PATH.exists():
        print(f"ERROR: baseline not found at {BASELINE_PATH}", file=sys.stderr)
        print("       run `regression_harness.py baseline` first", file=sys.stderr)
        return 2

    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    current = collect_state()

    diffs: list[str] = []
    new_files: list[str] = []
    removed: list[str] = []
    new_errors: list[str] = []
    fixed: list[str] = []

    for rel, info in current.items():
        if rel not in baseline:
            new_files.append(rel)
            if info["error"] is not None:
                new_errors.append(f"{rel}: fails to compile\n{info['error']}")
            continue
        base = baseline[rel]

        if base.get("skipped") is not False:
            diffs.append(f"{rel}: baseline lacks full compilation coverage")
        if info["replay_block"] is not base.get("replay_block"):
            diffs.append(f"{rel}: replay block changed")

        base_has_err = base.get("error") is not None
        cur_has_err = info["error"] is not None

        if cur_has_err and not base_has_err:
            new_errors.append(f"{rel}: now fails to compile\n{info['error']}")
            continue

        if not cur_has_err and base_has_err:
            fixed.append(rel)
            continue

        if base_has_err and cur_has_err:
            diffs.append(f"{rel}: baseline and current input both have compile errors")
            continue

        if info["hash"] != base.get("hash"):
            bh = base.get("hash")
            ch = info["hash"]
            bh_s = bh[:12] + "..." if bh else "None"
            ch_s = ch[:12] + "..." if ch else "None"
            diffs.append(f"{rel}: hash changed (was={bh_s}, now={ch_s})")

    for rel in baseline:
        if rel not in current:
            removed.append(rel)

    print("regression verify:")
    print(f"  baseline entries: {len(baseline)}")
    print(f"  current entries:  {len(current)}")
    print(f"  diffs:       {len(diffs)}")
    print(f"  new files:   {len(new_files)}")
    print(f"  removed:     {len(removed)}")
    print(f"  new errors:  {len(new_errors)}")
    print(f"  newly-fixed: {len(fixed)}")

    if new_files:
        print("\nNEW FILES (not in baseline — run `baseline` to register):")
        for f in new_files:
            print(f"  + {f}")

    if removed:
        print("\nREMOVED FROM DISK (in baseline, missing now):")
        for f in removed:
            print(f"  - {f}")

    if fixed:
        print("\nFIXED (were failing in baseline, now compile OK — rebaseline when ready):")
        for f in fixed:
            print(f"  ✓ {f}")

    if diffs:
        print("\nBASELINE DIFFS (REGRESSION):")
        for d in diffs:
            print(f"  ! {d}")

    if new_errors:
        print("\nNEW COMPILE ERRORS:")
        for e in new_errors:
            print(f"  X {e}")

    if diffs or new_errors or new_files or removed or fixed:
        print("\nRESULT: REGRESSION DETECTED")
        return 1

    print("\nRESULT: OK — no regressions")
    return 0


def cmd_list() -> int:
    current = collect_state()
    for rel in sorted(current):
        info = current[rel]
        tag = ("ERR " if info["error"] else "OK  ")
        hsh = info["hash"][:12] if info["hash"] else "-" * 12
        print(f"  [{tag}] {hsh}  {rel}")
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: regression_harness.py {baseline|verify|list}", file=sys.stderr)
        return 2
    cmd = sys.argv[1]
    if cmd == "baseline":
        return cmd_baseline()
    if cmd == "verify":
        return cmd_verify()
    if cmd == "list":
        return cmd_list()
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
