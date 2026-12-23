"""Which entries of the price table core refuses under --smt, and from when.
__s520_price_cliffs_v1__

A monitor, not a guard: it gates nothing. For every non-alias entry it asks
core's own pricing.get_price_for_smt, day by day, for the first UTC day the
entry is refused, so the 90-day rule and the removal rule are not copied
here. An entry is RED when that day is at most WINDOW days ahead, or past,
and no acknowledgement names it with that same day. It stays RED after the
day itself: a refusal that has begun is not a recovery. A re-read moves the
day, so an old acknowledgement stops counting by itself.

usage: price_cliffs.py [--window N] [--ack FILE] [--state-dir DIR]
--ack FILE       lines "MODEL YYYY-MM-DD", "#" starts a comment; a missing
                 file means no acknowledgements
--state-dir DIR  writes DIR/report.txt at every run; writes DIR/ok when
                 nothing is RED and removes it when something is
exit 0: the table was read, whatever it says; 2: it could not be read, and
DIR/ok is left as it was, to grow old."""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

if "__file__" in globals():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pricing  # noqa: E402

WINDOW = 21
HORIZON = 400


def refusal(table: pricing.PricingTable, name: str, day: date) -> str | None:
    try:
        pricing.get_price_for_smt(table, name, today=day)
    except ValueError as exc:
        return str(exc)
    return None


def first_refused(table: pricing.PricingTable, name: str,
                  until: date) -> tuple[date, str] | None:
    """The first day core refuses the entry, with core's words, or None."""
    entry = table.models[name]
    known = [d for d in (entry.verified_date, entry.removed_after) if d]
    day = min(known + [until])
    while day <= until:
        why = refusal(table, name, day)
        if why is not None:
            return day, why
        day += timedelta(days=1)
    return None


def read_acks(path: Path | None) -> set[tuple[str, date]]:
    acks: set[tuple[str, date]] = set()
    if path is None or not path.exists():
        return acks
    for number, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        words = line.split("#", 1)[0].split()
        if not words:
            continue
        if len(words) != 2:
            raise ValueError(f"{path}: line {number}: want MODEL YYYY-MM-DD")
        acks.add((words[0], date.fromisoformat(words[1])))
    return acks


def evaluate(table: pricing.PricingTable, today: date, window: int,
             acks: set[tuple[str, date]]) -> tuple[list[str], int]:
    """The report's lines and the number of RED entries."""
    edge = today + timedelta(days=window)
    rows: list[tuple[date, str, str, str]] = []
    never: list[str] = []
    used: set[tuple[str, date]] = set()
    for name in table.model_names():
        hit = first_refused(table, name, today + timedelta(days=HORIZON))
        if hit is None:
            never.append(name)
            continue
        day, why = hit
        if (name, day) in acks:
            state = "ACKED"
            used.add((name, day))
        else:
            state = "RED" if day <= edge else "LATER"
        rows.append((day, name, state, why))
    rows.sort()
    red = sum(state == "RED" for _, _, state, _ in rows)
    lines = [f"{state:<5} {name} refused from {day} "
             f"({(day - today).days:+d} days): {why}"
             for day, name, state, why in rows]
    lines += [f"NEVER {name} within {HORIZON} days" for name in never]
    lines += [f"UNUSED ack {name} {day}" for name, day in sorted(acks - used)]
    lines.append(f"RESULT: {'RED ' + str(red) if red else 'CLEAR'}")
    return lines, red


def _write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".price_cliffs.")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def main(argv: list[str] | None = None, today: date | None = None) -> int:
    parser = argparse.ArgumentParser(description="price cliffs under --smt")
    parser.add_argument("--window", type=int, default=WINDOW)
    parser.add_argument("--ack", type=Path)
    parser.add_argument("--state-dir", type=Path)
    args = parser.parse_args(argv)
    day = today or datetime.now(timezone.utc).date()
    try:
        table = pricing.load_pricing()
        lines, red = evaluate(table, day, args.window, read_acks(args.ack))
    except (OSError, ValueError) as exc:
        print(f"PRICE_CLIFFS cannot read: {exc}", file=sys.stderr)
        return 2
    lines.insert(0, f"PRICE_CLIFFS {day} UTC, window {args.window} days, "
                    f"layer {table.layer_index}, "
                    f"table {table.sha256()[:16]}, {table.source_path}")
    report = "\n".join(lines) + "\n"
    print(report, end="")
    if args.state_dir is not None:
        _write(args.state_dir / "report.txt", report)
        if red:
            (args.state_dir / "ok").unlink(missing_ok=True)
        else:
            _write(args.state_dir / "ok", lines[0] + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
