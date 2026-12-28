"""Compare committed NOUS inputs and emit a bounded Markdown report for CI."""
from collections import Counter
from enum import Enum
import html
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from behavioral_diff import BehavioralDiffResult, CostProjection, DiffItem, Severity, display_price


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def decode(raw):
    data = json.loads(raw, object_pairs_hook=unique)
    result = BehavioralDiffResult()
    if data.keys() != result.to_dict().keys():
        raise ValueError("Unexpected diff fields")
    for field in data.keys() - {"cost", "items"}:
        names = data[field]
        if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
            raise ValueError(field)
        setattr(result, field, names)
    if not isinstance(data["items"], list):
        raise ValueError("Expected items")
    for item in data["items"]:
        if not all(isinstance(v, str) and v for v in item.values()):
            raise ValueError("Invalid finding")
        result.items.append(DiffItem(item["category"], Severity(item["severity"]),
                                     item["message"], item.get("detail", "")))
    cost = data["cost"]
    if not isinstance(cost["per_soul"], list):
        raise ValueError("Expected per-soul projections")
    missing = {item.message for item in result.items
               if item.category == "cost" and item.severity == Severity.WARN}
    for row in cost["per_soul"]:
        if not isinstance(row["soul"], str) or not row["soul"]:
            raise ValueError("Invalid soul")
        for side in ("old", "new"):
            if row[side] is None and f"Soul {row['soul']}: {side} price unavailable" not in missing:
                raise ValueError("Missing pricing diagnostic")
        result.cost_projections.append(CostProjection(row["soul"], row["old"], row["new"]))
    for row in [cost, *cost["per_soul"]]:
        for key, value in row.items():
            if key in ("per_soul", "soul"):
                continue
            if value is None:
                continue
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Invalid cost")
            if key not in ("delta", "delta_pct") and value < 0:
                raise ValueError("Negative cost")
    if result.to_dict() != data:
        raise ValueError("Diff fields disagree with producer")
    return result


def compare(old, new):
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "cli.py"), "diff", str(old), str(new), "--json"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=90,
        )
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None
    return proc.stdout if proc.returncode == 0 else None


class Diagnostic(Enum):
    REPAIRED = "baseline syntax invalid, candidate static checks passed"
    INVALID = "candidate syntax invalid"
    BOTH = "both revisions have invalid syntax"
    VALIDATION = "baseline syntax invalid, candidate validation failed"
    TYPE = "baseline syntax invalid, candidate type check failed"
    GENERATION = "baseline syntax invalid, candidate generation check failed"


def inspect_sources(old, new):
    from lark.exceptions import UnexpectedInput
    from parser import parse_nous_file

    try:
        parse_nous_file(old)
    except UnexpectedInput:
        baseline_invalid = True
    else:
        baseline_invalid = False
    try:
        program = parse_nous_file(new)
    except UnexpectedInput:
        return Diagnostic.BOTH if baseline_invalid else Diagnostic.INVALID
    if not baseline_invalid:
        return None

    from codegen import CodegenSemanticError, assert_no_undefined_names, generate_python
    from typechecker import typecheck_program
    from validator import validate_program

    if not validate_program(program).ok:
        return Diagnostic.VALIDATION
    if not typecheck_program(program).ok:
        return Diagnostic.TYPE
    try:
        source = generate_python(program)
        compile(source, str(new), "exec")
        assert_no_undefined_names(source, str(new), required=True)
    except (CodegenSemanticError, SyntaxError):
        return Diagnostic.GENERATION
    return Diagnostic.REPAIRED


def diagnose(old, new):
    try:
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--diagnose", str(old), str(new)],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None
    if proc.returncode:
        return None
    return Diagnostic.__members__.get(proc.stdout.strip())


def changes(repo, base, head):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    start = git("merge-base", base, head).decode().strip()
    raw = git("diff", "--raw", "--no-abbrev", "--no-renames", "-z", start, head, "--", "*.nous")
    fields = iter(raw.split(b"\0")[:-1])
    with tempfile.TemporaryDirectory() as temp:
        old, new = (Path(temp) / name for name in ("old.nous", "new.nous"))
        for header, path in zip(fields, fields, strict=True):
            left, right, before, after, status = header.decode().split()
            modes = {left[1:], right} - {"000000"}
            output = None
            if not modes <= {"100644", "100755"}:
                status = "unsupported"
            elif status == "M":
                old.write_bytes(git("cat-file", "blob", before))
                new.write_bytes(git("cat-file", "blob", after))
                output = compare(old, new)
                if output is None:
                    output = diagnose(old, new)
            yield path.decode(errors="backslashreplace"), status, output


def literal(value):
    clean = value.encode("utf-8", "backslashreplace").decode()
    return "<code>" + html.escape(" ".join(clean.split())).replace("@", "&#64;") + "</code>"


def report(entries):
    counts = Counter()
    details = []
    for path, status, raw in entries:
        label = literal(path)
        if status in ("A", "D"):
            kind = "added" if status == "A" else "removed"
            counts[kind] += 1
            details.append(f"- {label} {kind}, no paired comparison")
            continue
        if status == "M" and isinstance(raw, Diagnostic):
            counts["failed"] += 1
            details.append(f"- {label} {raw.value}, no semantic comparison")
            continue
        try:
            if status != "M" or not raw:
                raise ValueError("Missing comparison")
            result = decode(raw)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            counts["failed"] += 1
            details.append(f"- {label} comparison failed or invalid output")
            continue
        if result.total_delta is None:
            counts["unpriced"] += 1
        counts["compared"] += 1
        details.append(f"- {label} estimated USD per cycle "
                       f"{display_price(result.total_old_cost)} to {display_price(result.total_new_cost)}")
        for field in ("souls_added", "souls_removed", "souls_modified", "messages_added", "messages_removed"):
            if names := getattr(result, field):
                details.append(f"  - {field.replace('_', ' ')} {literal(', '.join(names))}")
        for item in result.items:
            counts[item.severity.value] += 1
            details.append(f"  - {item.severity.value} {literal(item.category)} "
                           f"{literal(item.message)} {literal(item.detail) if item.detail else ''}".rstrip())
    ok = bool(details) and not counts["failed"] and not counts["unpriced"]
    title = "Incomplete" if not ok else ("Compared" if counts["compared"] else "Inventory only")
    summary = ", ".join(f"{counts[k]} {k}" for k in ("compared", "added", "removed", "failed"))
    if counts["unpriced"]:
        summary += f", {counts['unpriced']} with incomplete pricing"
    findings = ", ".join(f"{counts[s.value]} {s.value}" for s in reversed(Severity))
    body = f"## NOUS Behavioral Diff | {title}\n\n{summary}\n\nFindings in compared files: {findings}\n\n"
    for line in details:
        if len(body) + len(line) > 16000:
            body += "\nFurther details omitted. Counts cover all entries."
            break
        body += line + "\n"
    return body, ok


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--diagnose":
        result = inspect_sources(Path(sys.argv[2]), Path(sys.argv[3]))
        if result is not None:
            print(result.name)
        return 0
    try:
        body, ok = report(changes(ROOT, sys.argv[1], sys.argv[2]))
    except (OSError, ValueError, subprocess.CalledProcessError):
        body, ok = "## NOUS Behavioral Diff | Incomplete\n\nCould not read the revision pair.", False
    if not os.getenv("GITHUB_OUTPUT"):
        print(body)
    if output := os.getenv("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as stream:
            print("report=" + json.dumps(body, ensure_ascii=False), file=stream)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
