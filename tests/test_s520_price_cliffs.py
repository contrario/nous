"""scripts/price_cliffs.py and its tracked units.  __s520_price_cliffs_v1__

Every date is given, so nothing here depends on the day it runs. t07 checks
the shipped table against its own fields, a second derivation of the first
refused day that does not go through the tool's scan. The live timer, the
Asklepios block and the alert are host state and are not claimed here."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tomllib
from datetime import date, timedelta
from pathlib import Path

import pytest

import pricing

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts" / "price_cliffs.py"
_spec = importlib.util.spec_from_file_location("price_cliffs", TOOL)
assert _spec is not None and _spec.loader is not None
pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pc)

D = date(2030, 1, 1)
STALE = D + timedelta(days=pricing.STALENESS_ERROR_DAYS_UNDER_SMT + 1)
WARN = STALE - timedelta(days=21)
DAY = timedelta(days=1)


def _table(**extra: dict) -> pricing.PricingTable:
    entry = {"provider": "x", "input_per_1m": "1", "output_per_1m": "2",
             "verified_date": D}
    return pricing.PricingTable.model_validate(
        {"_schema_version": "2.0",
         "models": {n: {**entry, **e} for n, e in extra.items()}})


def _state(lines: list[str], name: str) -> str:
    return next(ln.split()[0] for ln in lines if ln.split()[1] == name)


def _run(monkeypatch: pytest.MonkeyPatch, table: pricing.PricingTable,
         today: date, *argv: str) -> int:
    monkeypatch.setattr(pc.pricing, "load_pricing", lambda: table)
    return pc.main(list(argv), today=today)


def test_t01_red_from_21_days_before_the_first_refused_day() -> None:
    t = _table(m={})
    assert pc.first_refused(t, "m", STALE + DAY)[0] == STALE
    lines, red = pc.evaluate(t, WARN - DAY, pc.WINDOW, set())
    assert (red, _state(lines, "m"), lines[-1]) == (0, "LATER", "RESULT: CLEAR")
    lines, red = pc.evaluate(t, WARN, pc.WINDOW, set())
    assert (red, _state(lines, "m"), lines[-1]) == (1, "RED", "RESULT: RED 1")


def test_t02_a_removal_before_the_age_limit_is_the_cliff() -> None:
    t = _table(m={"removed_after": D + timedelta(days=10)})
    day, why = pc.first_refused(t, "m", STALE)
    assert day == D + timedelta(days=11) and "removed on" in why


def test_t03_free_never_alias_not_listed_per_hour_always() -> None:
    t = _table(m={}, f={"pricing_model": "free", "input_per_1m": "0",
                        "output_per_1m": "0"},
               h={"pricing_model": "per_hour", "hourly_cost": "1"})
    t = pricing.PricingTable.model_validate(
        {"_schema_version": "2.0", "models": {
            **{n: e.model_dump(exclude_none=True) for n, e in t.models.items()},
            "a": {"alias_of": "m"}}})
    lines, red = pc.evaluate(t, D, pc.WINDOW, set())
    assert [_state(lines, n) for n in ("m", "f", "h")] == ["LATER", "NEVER", "RED"]
    assert red == 1 and not any(ln.split()[1] == "a" for ln in lines)


def test_t04_a_refusal_that_has_begun_stays_red() -> None:
    t = _table(m={})
    for today in (STALE - DAY, STALE, STALE + DAY, STALE + timedelta(days=200)):
        assert pc.evaluate(t, today, pc.WINDOW, set())[1] == 1, today


def test_t05_an_ack_names_the_model_and_the_day() -> None:
    t = _table(m={})
    lines, red = pc.evaluate(t, STALE, pc.WINDOW, {("m", STALE)})
    assert red == 0 and _state(lines, "m") == "ACKED"
    lines, red = pc.evaluate(t, STALE, pc.WINDOW, {("m", STALE - DAY)})
    assert red == 1 and f"UNUSED ack m {STALE - DAY}" in lines
    reread = _table(m={"verified_date": D + timedelta(days=60)})
    later = STALE + timedelta(days=60)
    lines, red = pc.evaluate(reread, later, pc.WINDOW, {("m", STALE)})
    assert red == 1 and f"UNUSED ack m {STALE}" in lines


def test_t06_the_marker(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                        capsys: pytest.CaptureFixture[str]) -> None:
    t, ok, ack = _table(m={}), tmp_path / "ok", tmp_path / "ack"
    args = ("--ack", str(ack), "--state-dir", str(tmp_path))
    assert _run(monkeypatch, t, WARN - DAY, *args) == 0 and ok.is_file()
    assert _run(monkeypatch, t, WARN, *args) == 0 and not ok.exists()
    report = (tmp_path / "report.txt").read_text()
    assert "RED   m refused from " + str(STALE) in report
    ack.write_text(f"# known\nm {STALE}  # replaced by n\n")
    assert _run(monkeypatch, t, WARN, *args) == 0 and ok.is_file()
    assert ok.stat().st_mode & 0o777 == 0o644
    before = ok.stat().st_mtime_ns
    ack.write_text("m soon\n")
    assert _run(monkeypatch, t, WARN, *args) == 2
    assert ok.stat().st_mtime_ns == before
    assert "cannot read" in capsys.readouterr().err
    assert sorted(p.name for p in tmp_path.iterdir()) == ["ack", "ok", "report.txt"]


def test_t07_the_shipped_table_by_its_own_fields() -> None:
    t = pricing.PricingTable.model_validate(
        tomllib.loads((ROOT / "pricing" / "defaults.toml").read_text("utf-8")))
    names = t.model_names()
    assert len(names) > 5
    for name in names:
        e = t.models[name]
        want = []
        if e.pricing_model == "per_hour":
            want.append(e.verified_date)
        if e.pricing_model != "free" and e.verified_date:
            want.append(e.verified_date + timedelta(
                days=pricing.STALENESS_ERROR_DAYS_UNDER_SMT + 1))
        if e.removed_after:
            want.append(e.removed_after + DAY)
        hit = pc.first_refused(t, name, date(2100, 1, 1)) if want else None
        assert (hit[0] if hit else None) == (min(want) if want else None), name


def test_t08_the_command_reads_the_shipped_table(tmp_path: Path) -> None:
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path)}
    r = subprocess.run([sys.executable, "-I", "-B", str(TOOL)], cwd=tmp_path,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert str(ROOT / "pricing" / "defaults.toml") in r.stdout.splitlines()[0]
    assert r.stdout.splitlines()[-1].startswith("RESULT: ")


def test_t09_the_tracked_units_agree() -> None:
    unit = (ROOT / "infra/systemd/nous-price-cliffs.service").read_text()
    timer = (ROOT / "infra/systemd/nous-price-cliffs.timer").read_text()
    block = tomllib.loads(
        (ROOT / "infra/asklepios/nous-price-cliffs.toml").read_text())
    (svc,) = block["services"]["nous-price-cliffs"]
    for line in ("Type=oneshot", "DynamicUser=yes", "PrivateNetwork=yes",
                 "ProtectSystem=strict", "StateDirectory=nous-price-cliffs"):
        assert line in unit.splitlines(), line
    assert "/scripts/price_cliffs.py --ack /etc/nous-price-cliffs.ack " \
           "--state-dir /var/lib/nous-price-cliffs\n" in unit
    assert "OnCalendar=*-*-* 06:20:00 UTC" in timer.splitlines()
    assert svc["file_path"] == "/var/lib/nous-price-cliffs/ok"
    assert svc["probe_type"] == "file_fresh"
    assert 86400 + 300 < svc["max_age_sec"] < 2 * 86400
    assert svc["heal"] == {"enabled": False}
