"""Ruling of S523: a soul whose retries are used up is not recovered, and
goes on to its next cycle one heartbeat later. A soul whose heal matched
no rule stops, as before."""
from __future__ import annotations

import asyncio
import logging
import types
from typing import Any

import pytest

import runtime
from codegen import generate_python
from parser import parse_nous

SOURCE = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 7s
}
soul A {
    mind: deepseek-flash @ Tier3
    senses: [http_get]
    memory { n: int = 0 }
    instinct {
        sense http_get(url: "http://x")
        remember n += 1
    }
    heal { on api_error => retry(2, exponential) }
}
"""


def _runner(calls: list[str], fail: int, error: str = "api_error") -> Any:
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(SOURCE)), "generated", "exec"), ns)
    rt = ns["build_runtime"]()

    async def call(tool: str, *args: Any, **kwargs: Any) -> str:
        calls.append(tool)
        if len(calls) <= fail:
            raise RuntimeError(error)
        return "ok"

    rt.sense_executor = types.SimpleNamespace(call=call)
    return rt, rt._runners[0]


@pytest.fixture
def waits(monkeypatch) -> list[float]:
    """Every wait the runner makes, taken at once; retries do not sleep."""
    seen: list[float] = []
    real = asyncio.sleep

    async def wait(self: Any, seconds: float) -> None:
        seen.append(seconds)
        if len(seen) >= 3:
            self.stop()
        await real(0)

    monkeypatch.setattr(runtime.SoulRunner, "_sleep_or_shutdown", wait)
    monkeypatch.setattr(asyncio, "sleep", lambda s, *a: real(0))
    return seen


def test_the_soul_goes_on_one_heartbeat_later(waits, caplog) -> None:
    calls: list[str] = []
    rt, runner = _runner(calls, fail=3)
    with caplog.at_level(logging.WARNING, logger="nous.runtime"):
        asyncio.run(runner.run(rt.channels))
    assert len(calls) == 5  # one and two retries, then two good cycles
    assert waits == [7, 7, 7]
    assert runner._instinct.__self__.n == 2
    assert "did not recover" in caplog.text
    assert "unrecoverable" not in caplog.text


def test_heal_says_what_happened() -> None:
    async def answers() -> list[Any]:
        out = []
        for fail, error in ((0, "api_error"), (99, "api_error"), (99, "other")):
            _, runner = _runner([], fail, error)
            out.append(await runner._heal(RuntimeError(error)))
        return out

    real, asyncio.sleep = asyncio.sleep, lambda s, *a: real(0)
    try:
        assert asyncio.run(answers()) == [True, None, False]
    finally:
        asyncio.sleep = real


def test_an_error_no_rule_matches_still_stops_the_soul(waits, caplog) -> None:
    calls: list[str] = []
    rt, runner = _runner(calls, fail=99, error="other")
    asyncio.run(runner.run(rt.channels))
    assert len(calls) == 1 and waits == [] and not runner._alive
    assert "unrecoverable, stopping" in caplog.text


def test_the_immune_engine_is_asked_before_the_wait(waits) -> None:
    asked: list[str] = []

    class Immune:
        async def handle_error(self, name: str, error: Exception, state: Any) -> Any:
            asked.append(name)
            return True, "ok"

    rt, runner = _runner([], fail=3)
    runner._immune_engine = Immune()
    asyncio.run(runner.run(rt.channels))
    assert asked == ["A"] and waits[0] == 2  # its own backoff, not a heartbeat


def test_shutdown_ends_the_wait_at_once(monkeypatch) -> None:
    rt, runner = _runner([], fail=99)
    real = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda s, *a: real(0))

    async def go() -> None:
        runner._shutdown_event = asyncio.Event()
        task = asyncio.create_task(runner.run(rt.channels))
        for _ in range(50):
            await real(0)
        assert not task.done()
        runner._shutdown_event.set()
        await asyncio.wait_for(task, 1)

    asyncio.run(go())
