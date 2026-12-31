"""An event log that takes no more events ends the soul: no heal rule and no
immune engine is given that error, whatever the log's file is called (S526).

The immune engine's built-in answers match words in an error's text, and the
text holds the path: with e.jsonl it met "json" and recovered, with e.log it
asked a model. Both names are run here for that reason.

# __s526_store_not_healed_tests_v1__
"""
from __future__ import annotations

import asyncio
import logging
import os
import types
from pathlib import Path
from typing import Any

import httpx
import pytest

from codegen import generate_python
from parser import parse_nous
from replay_store import EventStoreError

SRC = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 1s
    replay { enabled: true
        mode: record
        store: jsonl
        path: "%(path)s"
        fsync: every_event }
    policy P { kind: "%(kind)s"
        signal: %(signal)s
        weight: 1.0
        action: %(action)s }
}
message M { v: int }
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    memory { n: int = 0 }
    instinct { %(a)s }
    heal { %(rule)s
        on timeout => retry(2, fixed) }
    immune_system { adaptive_recovery: true }
    %(extra)s
}
%(more)s
"""
LISTENER = """soul B {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    instinct { let m = listen A::M
        let r = sense http_get(url: "http://x") }
    heal { on event => retry(2, fixed) }
    immune_system { adaptive_recovery: true }
}
nervous_system { A -> B }
"""
RULE = "on event => retry(2, fixed)"  # "event" is in the store's error
SENSE = 'let r = sense http_get(url: "http://x")'
NAMES = ["e.jsonl", "e.log"]
CLONES = """mitosis { trigger: cycle_count > 1000
        max_clones: 2
        cooldown: 1s
        verify: false }"""


def _src(path: Path, action: str = "log_only", a: str = SENSE, more: str = "",
         kind: str = "sense.invoke", signal: str = "true", extra: str = "",
         rule: str = RULE) -> str:
    return SRC % dict(path=path, action=action, a=a, more=more, kind=kind,
                      signal=signal, extra=extra, rule=rule)


@pytest.fixture(params=[True, False], ids=["key", "no_key"])
def sent(request, monkeypatch) -> list[str]:
    """The bodies of the model requests that would leave; none does."""
    out: list[str] = []

    class Resp:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict[str, Any]:
            return {"choices": [{"message": {"content": "x"}}], "usage": {}}

    class Client:
        def __init__(self, *a: Any, **k: Any) -> None: ...

        async def __aenter__(self) -> "Client":
            return self

        async def __aexit__(self, *a: Any) -> bool:
            return False

        async def post(self, url: str, **k: Any) -> Resp:
            out.append(str(k.get("json")))
            return Resp()

    monkeypatch.setattr(httpx, "AsyncClient", Client)
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "MISTRAL_API_KEY",
                "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    if request.param:
        monkeypatch.setenv("DEEPSEEK_API_KEY", "not-a-key")
    return out


class World:
    """A generated runtime whose log fails once, at one event of one soul."""

    def __init__(self, src: str) -> None:
        ns: dict[str, Any] = {"__name__": "generated"}
        exec(compile(generate_python(parse_nous(src)), "generated", "exec"), ns)
        self.rt = ns["build_runtime"]()
        self.ran: list[str] = []
        self.fail: list[Exception] = []
        self.rt.sense_executor.call = self._call
        self.given: list[tuple[str, str]] = []  # what heal and immune were given
        for r in self.rt._runners:
            self.watch(r)
        engine = self.rt._immune_engine
        real = engine.handle_error

        async def handle(name: str, error: Exception, state: Any = None) -> Any:
            self.given.append(("immune", f"{type(error).__name__}: {error}"))
            return await real(name, error, state)

        engine.handle_error = handle

    def watch(self, runner: Any) -> None:
        heal = runner._heal

        async def healed(error: Exception) -> Any:
            self.given.append(("heal", f"{type(error).__name__}: {error}"))
            return await heal(error)

        runner._heal = healed

    async def _call(self, tool: str, kwargs: Any) -> str:
        self.ran.append(tool)
        if self.fail:
            raise self.fail.pop()
        return "ok"

    def break_at(self, kind: str, soul: str = "A", nth: int = 1) -> None:
        store = self.rt.replay_ctx.store
        real, seen = store.append, [0]

        def append(**kw: Any) -> Any:
            if (kw["kind"], kw["soul"]) != (kind, soul):
                return real(**kw)
            seen[0] += 1
            if seen[0] != nth:
                return real(**kw)
            with pytest.MonkeyPatch.context() as m:
                def bad(fd: int) -> None:
                    raise OSError(28, "No space left on device")
                m.setattr(os, "fsync", bad)
                return real(**kw)

        store.append = append

    def run(self, until: Any = None, limit: float = 4.0) -> None:
        """rt.run() until every runner ended, or `until` holds."""
        done = until or (lambda: all(not r._alive for r in self.rt._runners))

        async def go() -> None:
            t = asyncio.create_task(self.rt.run(install_signal_handlers=False))
            try:
                async with asyncio.timeout(limit):
                    while not done():
                        await asyncio.sleep(0.01)
            finally:
                self.rt._shutdown.set()
                t.cancel()
                await asyncio.gather(t, return_exceptions=True)

        asyncio.run(go())


def _critical(caplog, soul: str) -> list[str]:
    return [r.getMessage() for r in caplog.records
            if r.levelno == logging.CRITICAL and f"[{soul}]" in r.getMessage()]


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("rule", [RULE, ""], ids=["rule", "no_rule"])
@pytest.mark.parametrize("action", ["block", "log_only"])
def test_a_heartbeat_soul_ends_and_nothing_mends_it(
        tmp_path, caplog, sent, name, action, rule) -> None:
    w = World(_src(tmp_path / name, action, rule=rule))
    w.break_at("governance.intervention")
    w.run()
    assert (w.given, sent, w.ran) == ([], [], [])
    (line,) = _critical(caplog, "A")
    assert "event log" in line and str(tmp_path / name) in line


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("rule", [RULE, ""], ids=["rule", "no_rule"])
@pytest.mark.parametrize("action", ["block", "log_only"])
def test_a_listener_soul_ends_and_nothing_mends_it(
        tmp_path, caplog, sent, name, action, rule) -> None:
    more = LISTENER if rule else LISTENER.replace("on event", "on timeout")
    w = World(_src(tmp_path / name, action, a="speak M(v: 1)", more=more,
                   signal='soul == "B"', rule=rule))
    w.break_at("governance.intervention", soul="B")
    w.run()  # B ends, and A at its next wake
    assert (w.given, sent, w.ran) == ([], [], [])
    assert len(_critical(caplog, "A")) == len(_critical(caplog, "B")) == 1


@pytest.mark.parametrize("name", NAMES)
def test_a_retry_that_meets_the_broken_log_ends_the_soul(
        tmp_path, caplog, sent, name) -> None:
    """The first error is an ordinary one and goes to its heal rule; the log
    breaks inside the retry, where the rule's own code would swallow it."""
    w = World(_src(tmp_path / name, signal="false"))
    w.fail.append(TimeoutError("slow"))
    w.break_at("cycle.start", nth=2)
    w.run()
    assert [k for k, _ in w.given] == ["heal"] and "slow" in w.given[0][1]
    assert sent == [] and w.ran == ["http_get"]
    assert len(_critical(caplog, "A")) == 1


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("kind", ["sense.error", "cycle.end"])
def test_an_error_the_log_did_not_take_is_not_mended(
        tmp_path, caplog, sent, name, kind) -> None:
    w = World(_src(tmp_path / name, signal="false"))
    w.fail.append(TimeoutError("slow"))
    w.break_at(kind)
    w.run()
    assert (w.given, sent, w.ran) == ([], [], ["http_get"])
    assert len(_critical(caplog, "A")) == 1


@pytest.mark.parametrize("name", NAMES)
def test_a_clone_ends_the_same_way(tmp_path, caplog, sent, name) -> None:
    w = World(_src(tmp_path / name, extra=CLONES))
    engine = w.rt._mitosis_engine
    parent, = w.rt._runners
    parent._alive = False  # only the clone runs

    async def go() -> None:
        config = engine._configs["A"]
        assert await engine._spawn_clone("A", "A_clone_1", 1, config, "skipped")
        clone = engine._find_runner("A_clone_1")
        clone._immune_engine = w.rt._immune_engine
        w.watch(clone)
        # a clone records under the name of the soul its class is of
        w.break_at("governance.intervention", soul="A")
        await asyncio.wait_for(engine._clone_tasks["A_clone_1"], 4)
        assert not clone._alive

    asyncio.run(go())
    assert (w.given, sent, w.ran) == ([], [], [])
    assert len(_critical(caplog, "A_clone_1")) == 1


@pytest.mark.parametrize("action,match", [
    ("log_only", "event refused"), ("block", "may or may not be in the file")])
def test_a_broken_log_reaches_the_owner_of_a_runner_that_asks(
        tmp_path, action, match) -> None:
    w = World(_src(tmp_path / "e.log", action))
    w.break_at("governance.intervention")
    runner, = w.rt._runners
    runner._raise_unhandled = True  # as multiworld.py sets it
    with pytest.raises(EventStoreError, match=match):
        asyncio.run(asyncio.wait_for(runner.run(w.rt.channels), 4))


def test_a_soul_a_policy_stopped_does_not_wait_out_its_heartbeat(
        tmp_path, caplog) -> None:
    w = World(_src(tmp_path / "e.log", "block"))
    w.break_at("governance.intervention")
    w.rt._runners[0]._heartbeat = 60
    w.run()
    said = [r.getMessage() for r in caplog.records if "ended by a policy" in r.getMessage()]
    assert len(said) == len(_critical(caplog, "A")) == 1  # the stop is said first


def test_a_closed_log_ends_the_soul_too(tmp_path, caplog, sent) -> None:
    w = World(_src(tmp_path / "e.log"))
    w.rt.replay_ctx.store.close()
    w.run()
    assert (w.given, sent, w.ran) == ([], [], [])
    (line,) = _critical(caplog, "A")
    assert "store is closed" in line


def test_an_ordinary_error_is_still_healed(tmp_path, caplog) -> None:
    w = World(_src(tmp_path / "e.log", signal="false"))
    w.fail.append(TimeoutError("slow"))
    w.run(until=lambda: len(w.ran) >= 3)
    assert [k for k, _ in w.given] == ["heal"]
    assert _critical(caplog, "A") == []


def test_a_soul_without_a_record_is_untouched(tmp_path) -> None:
    src = _src(tmp_path / "e.log", signal="false").replace("mode: record", "mode: off")
    w = World(src)
    assert getattr(w.rt.replay_ctx, "store", None) is None
    w.fail.append(ValueError("event trouble"))
    w.run(until=lambda: len(w.ran) >= 2)
    assert w.given[0][0] == "heal"
