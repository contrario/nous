"""An event log whose write failed takes no event after it, tries nothing
again and gives no number out twice (S526).

The faults are the system's own where they can be: RLIMIT_FSIZE cuts a line
or refuses it whole; only the failing fsync is a stand-in.

# __s526_store_broken_tests_v1__
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import resource
import types
from pathlib import Path
from typing import Any, Iterator

import pytest

from codegen import generate_python, policy_engine
from intervention import InterventionBlocked
from parser import parse_nous
from replay_runtime import ReplayContext
from replay_store import EventStore, EventStoreError

FAULTS = ["fsync", "flush", "cut"]


@contextlib.contextmanager
def _fault(kind: str, path: Path) -> Iterator[None]:
    """fsync: the line is written, the fsync fails. flush: no byte of the line
    is taken. cut: 40 bytes of it are."""
    if kind == "fsync":
        with pytest.MonkeyPatch.context() as m:
            def bad(fd: int) -> None:
                raise OSError(28, "No space left on device")
            m.setattr(os, "fsync", bad)
            yield
        return
    old = resource.getrlimit(resource.RLIMIT_FSIZE)
    size = path.stat().st_size + (40 if kind == "cut" else 0)
    resource.setrlimit(resource.RLIMIT_FSIZE, (size, old[1]))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, old)


def _open(tmp_path: Path, fsync: str = "every_event") -> tuple[EventStore, Path]:
    path = tmp_path / "e.jsonl"
    store = EventStore.open(path, mode="record", fsync=fsync)
    store.append("A", 1, "cycle.start", {})
    return store, path


@pytest.mark.parametrize("fsync", ["every_event", "every_second", "off"])
@pytest.mark.parametrize("fault", FAULTS)
def test_nothing_is_taken_after_a_failed_write(tmp_path, fault, fsync) -> None:
    store, path = _open(tmp_path, fsync)
    store._last_fsync = 0.0
    before = path.read_bytes()
    if (fault, fsync) == ("fsync", "off"):
        with _fault(fault, path):
            store.append("A", 1, "x", {})  # nothing is synced, nothing fails
        return
    with _fault(fault, path), pytest.raises(EventStoreError) as e:
        store.append("A", 1, "governance.intervention", {"action": "block"})
    text = str(e.value)
    assert "event 1 (governance.intervention)" in text and str(path) in text
    assert "may or may not be in the file" in text
    assert isinstance(e.value.__cause__, OSError)
    left = path.read_bytes()
    assert left.startswith(before)
    extra = left[len(before):]
    assert {"fsync": extra.endswith(b"\n"), "flush": extra == b"",
            "cut": len(extra) == 40}[fault]
    # the fault is over, and still nothing is taken
    for _ in range(2):
        with pytest.raises(EventStoreError, match="refused.*event 1") as e2:
            store.append("A", 1, "cycle.end", {})
        assert type(e2.value) is EventStoreError
    assert store.seq_counter == 1 and store.broken
    store.close()
    assert path.read_bytes() == left  # no buffered byte came later


def test_what_the_buffer_holds_is_not_written_when_room_comes_back(
        tmp_path, monkeypatch) -> None:
    store, path = _open(tmp_path)
    before = path.read_bytes()
    free = resource.getrlimit(resource.RLIMIT_FSIZE)
    real = EventStore._break

    def room(self: EventStore, why: str) -> None:
        resource.setrlimit(resource.RLIMIT_FSIZE, free)
        real(self, why)

    monkeypatch.setattr(EventStore, "_break", room)
    with _fault("flush", path), pytest.raises(EventStoreError):
        store.append("A", 1, "x", {})
    store.close()
    assert path.read_bytes() == before


def test_a_store_that_did_not_fail_is_not_broken(tmp_path) -> None:
    store, path = _open(tmp_path)
    with pytest.raises(TypeError):
        store.append("A", 1, "x", {"v": object()})  # nothing was written
    assert store.broken == ""
    store.append("A", 1, "cycle.end", {})
    store.close()
    assert EventStore.open(path, mode="replay").verify() == (True, None, None)


def test_an_interrupted_write_breaks_the_store_and_passes_on(
        tmp_path, monkeypatch) -> None:
    store, _ = _open(tmp_path)

    def stop(fd: int) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(os, "fsync", stop)
        with pytest.raises(KeyboardInterrupt):
            store.append("A", 1, "x", {})
    with pytest.raises(EventStoreError, match="refused"):
        store.append("A", 1, "y", {})


def test_a_line_cut_in_a_write_is_not_resumed(tmp_path) -> None:
    store, path = _open(tmp_path)
    with _fault("cut", path), pytest.raises(EventStoreError):
        store.append("A", 1, "x", {})
    store.close()
    left = path.read_bytes()
    with pytest.raises(EventStoreError, match="not written whole") as e:
        EventStore.open(path, mode="record")
    assert str(path) in str(e.value) and path.read_bytes() == left


@pytest.mark.parametrize("fault,seqs", [("fsync", [0, 1, 2]), ("flush", [0, 1])])
def test_a_file_of_whole_lines_is_resumed_from_what_it_holds(
        tmp_path, fault, seqs) -> None:
    store, path = _open(tmp_path)
    with _fault(fault, path), pytest.raises(EventStoreError):
        store.append("A", 1, "x", {})
    store.close()
    with EventStore.open(path, mode="record") as again:
        again.append("A", 2, "cycle.start", {})
    read = EventStore.open(path, mode="replay")
    assert [ev.seq_id for ev in read] == seqs
    assert read.verify() == (True, None, None)


def test_a_failed_fsync_at_the_close_is_said(tmp_path, caplog) -> None:
    store, path = _open(tmp_path, "off")
    with _fault("fsync", path):
        store.close()
    assert [r.levelno for r in caplog.records] == [logging.ERROR]
    assert "may not be in" in caplog.text and str(path) in caplog.text


# A recording run -------------------------------------------------------------

SRC = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 1s
    replay { enabled: true
        mode: record
        store: jsonl
        path: "%s"
        fsync: every_event }
    policy P { kind: "%s"
        signal: true
        weight: 1.0
        action: %s }
}
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    instinct { let r = sense http_get(url: "http://x") }
    heal { on timeout => retry(2, exponential) }
}
"""


def _soul(path: Path, action: str) -> tuple[Any, Any, list[str]]:
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(SRC % (path, "sense.invoke", action))),
                 "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    ran: list[str] = []

    async def call(tool: str, kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    rt.sense_executor = types.SimpleNamespace(call=call)
    return rt.replay_ctx.store, rt._runners[0]._instinct.__self__, ran


def _fail_at(store: EventStore, path: Path, kind: str, fault: str) -> None:
    real = store.append

    def append(**kw: Any) -> Any:
        if kw["kind"] != kind:
            return real(**kw)
        with _fault(fault, path):
            return real(**kw)

    store.append = append  # type: ignore[method-assign]


def _policy_lines(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records
            if r.getMessage().startswith("policy ")]


@pytest.mark.parametrize("fault", FAULTS)
@pytest.mark.parametrize("action,want", [
    ("block", InterventionBlocked), ("log_only", EventStoreError)])
def test_no_action_runs_in_a_run_that_cannot_record(
        tmp_path, caplog, fault, action, want) -> None:
    """A stop stays a stop, not an error to heal. Under log_only the policy
    lets the action go, and the sense that cannot be recorded does not run."""
    path = tmp_path / "e.jsonl"
    store, soul, ran = _soul(path, action)
    _fail_at(store, path, "governance.intervention", fault)
    with pytest.raises(want):
        asyncio.run(soul.instinct())
    (line,) = _policy_lines(caplog)
    assert line.startswith(f"policy {action} at sense.invoke, soul A cycle 1: P")
    assert "governance.intervention may not be recorded" in line
    assert " not recorded" not in line
    with pytest.raises(EventStoreError, match="refused"):
        asyncio.run(soul.instinct())  # the next cycle does not begin
    assert ran == []
    store.close()


def test_a_cycle_that_cannot_record_its_end_says_so(tmp_path) -> None:
    path = tmp_path / "e.jsonl"
    store, soul, ran = _soul(path, "log_only")
    _fail_at(store, path, "cycle.end", "fsync")
    with pytest.raises(EventStoreError, match="cycle.end"):
        asyncio.run(soul.instinct())
    assert ran == ["http_get"]


def test_a_decision_a_broken_store_refused_was_not_recorded(
        tmp_path, caplog) -> None:
    path = tmp_path / "e.jsonl"
    store = EventStore.open(path, mode="record")
    ctx = ReplayContext(store=store, mode="record", intervention_engine=policy_engine(
        parse_nous(SRC % (path, "llm.request", "block"))))
    for fault in (True, False):
        with _fault("fsync", path) if fault else contextlib.nullcontext():
            with pytest.raises(InterventionBlocked):
                ctx.ask_llm("A", 1, "p", "m", [{"role": "user", "content": "x"}],
                            0.0, caller="dream")
    first, second = _policy_lines(caplog)
    assert "may not be recorded" in first
    assert "governance.intervention not recorded" in second
    store.close()
    assert len([json.loads(x) for x in path.read_text().splitlines()]) == 1
