"""What S523 added when PR 4 landed: a chained policy signal is asked
whole, and the release gate names multiworld.py."""
from __future__ import annotations

import asyncio
import types
import zipfile
from pathlib import Path
from typing import Any

import pytest

from codegen import generate_python
from intervention import InterventionBlocked
from parser import parse_nous
from scripts import release

SOURCE = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 5m
    replay {
        enabled: true
        mode: record
        store: jsonl
        path: "%(log)s"
    }
    policy P {
        kind: "sense.invoke"
        signal: %(signal)s
        weight: 1.0
        action: block
    }
}
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    instinct { let r = sense http_get(url: "http://x") }
    heal { on timeout => retry(2, exponential) }
}
"""


def _sense_ran(tmp_path: Path, signal: str) -> bool:
    source = SOURCE % {"log": tmp_path / "l.jsonl", "signal": signal}
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(source)), "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    ran: list[str] = []

    async def call(tool: str, *args: Any, **kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    try:
        rt.sense_executor = types.SimpleNamespace(call=call)
        soul = rt._runners[0]._instinct.__self__
        try:
            asyncio.run(soul._sense("http_get", url="http://x"))
        except InterventionBlocked:
            assert ran == []
        return bool(ran)
    finally:
        rt.replay_ctx.store.close()


HIT, MISS = 'sense == "http_get"', 'sense == "other"'


@pytest.mark.parametrize("signal,ran", [
    (f"{MISS} || {MISS} || {HIT}", False),
    (f"{MISS} || {MISS} || {MISS} || {HIT}", False),
    (f"{MISS} || {MISS} || {MISS}", True),
    (f"{HIT} && {HIT} && {MISS}", True),
    (f"{HIT} && {HIT} && {HIT}", False),
], ids=["or3", "or4", "or3_miss", "and3_miss", "and3"])
def test_a_blocking_policy_reads_every_operand(tmp_path, signal, ran) -> None:
    assert _sense_ran(tmp_path, signal) is ran


def test_the_wheel_gate_names_multiworld(tmp_path) -> None:
    wheel = tmp_path / "empty.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("x", "")
    with pytest.raises(release.ReleaseError, match=r"'multiworld\.py'"):
        release.phase_wheel_gate(wheel, "0")
