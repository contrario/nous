"""What is left of a policy's decision when the trace or the event log cannot
hold it (S526): no signed trace of a run a policy ended, and a log line for a
governance.intervention event the store refused.

# __s526_stop_evidence_tests_v1__
"""
from __future__ import annotations

import asyncio
import json
import logging
import types
from pathlib import Path
from typing import Any

import pytest

import nous_ast_runner
import nous_runtime
from cli import cmd_run
from codegen import generate_python
from intervention import InterventionAborted, InterventionBlocked
from nous_ast_runner import execute_program
from nous_trace import TraceEnvelope, verify_trace_signature
from parser import parse_nous

SRC = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 1s
    cost_cap: 1.00 USD
    max_ticks: 5
    %(replay)s
    policy P { kind: "%(kind)s"
        signal: %(signal)s
        weight: 1.0
        action: %(action)s }
}
message M { v: int }
soul A {
    mind: claude-haiku-4-5 @ Tier1
    tokens: input = 100 output = 100
    senses: [http_get]
    instinct { %(instinct)s }
    heal { on timeout => retry(2, exponential) }
}
%(top)s
"""
SENSE = 'let r = sense http_get(url: "http://x")'
LISTENER = """soul B {
    mind: claude-haiku-4-5 @ Tier1
    tokens: input = 100 output = 100
    instinct { let m = listen A::M }
    heal { on timeout => retry(2, exponential) }
}
nervous_system { A -> B }
"""
NO_EVENT = "no event for a policy decision"
BAD = "no_such_name > 1.0"
STOPS = [("block", InterventionBlocked), ("abort_cycle", InterventionAborted)]


def _src(kind: str = "llm.request", signal: str = "true", action: str = "block",
         instinct: str = "speak M(v: 1)", log: Any = None, top: str = "") -> str:
    replay = "" if log is None else (
        "replay { enabled: true\n mode: record\n store: jsonl\n"
        f' path: "{log}"\n fsync: every_event }}')
    return SRC % dict(replay=replay, kind=kind, signal=signal, action=action,
                      instinct=instinct, top=top)


# nous run --emit-trace -------------------------------------------------------

class _Tier:
    available = True
    is_free = True
    name = "T1"
    model = "m-1"

    async def call(self, system: str, user: str) -> dict[str, Any]:
        return {"success": True, "text": "t", "cost": 0.0,
                "tokens_in": 1, "tokens_out": 1}


@pytest.fixture
def live(monkeypatch, tmp_path) -> Path:
    monkeypatch.setattr(nous_runtime, "RUNTIME_TIERS", [_Tier()])
    monkeypatch.setenv("NOUS_TRACE_DIR", str(tmp_path))
    monkeypatch.setattr(nous_ast_runner, "_extract_heartbeat", lambda w: 0)
    return tmp_path


def _run(src: str, cycles: int = 2, **kw: Any) -> str:
    return asyncio.run(execute_program(
        parse_nous(src), mode="live", max_cycles=cycles, source_text=src, **kw))


def _stops(d: Path) -> list[tuple[str, int]]:
    rlog = json.loads((d / "runtime_w_live.json").read_text())
    return [(e["soul"], e["cycle"]) for e in rlog if e["type"] == "policy_stop"]


@pytest.mark.parametrize("action", ["block", "abort_cycle"])
def test_no_trace_is_written_of_a_run_a_policy_ended(live, action) -> None:
    with pytest.raises(RuntimeError, match=NO_EVENT) as e:
        _run(_src(action=action), emit_trace=True)
    assert "cycle 1 of A" in str(e.value) and "and 1 more" in str(e.value)
    assert sorted(p.name for p in live.iterdir()) == ["runtime_w_live.json"]
    assert _stops(live) == [("A", 1), ("A", 2)]


@pytest.mark.parametrize("signal,ended", [
    ("cycle == 1", [("A", 1)]), ("cycle == 2", [("A", 2)])])
def test_one_ended_cycle_is_enough(live, signal, ended) -> None:
    with pytest.raises(RuntimeError, match=NO_EVENT) as e:
        _run(_src(signal=signal), emit_trace=True)
    assert f"cycle {ended[0][1]} of A" in str(e.value) and "'P'" in str(e.value)
    assert not (live / "trace_w_live.json").exists()
    assert _stops(live) == ended


def test_a_stopped_listener_refuses_the_trace_too(live, monkeypatch) -> None:
    monkeypatch.setattr(nous_ast_runner.NousRuntime, "listen",
                        lambda self, soul, ch, timeout=0: asyncio.sleep(0, "m"))
    with pytest.raises(RuntimeError, match="of B"):
        _run(_src(signal='soul == "B"', top=LISTENER), cycles=1, emit_trace=True)
    assert _stops(live) == [("B", 1)]


def test_the_capture_holds_no_envelope_of_a_stopped_run(live) -> None:
    cap: dict[str, Any] = {}
    with pytest.raises(RuntimeError, match=NO_EVENT):
        _run(_src(), emit_trace=True, trace_capture=cap)
    assert cap == {}
    assert _stops(live) == [("A", 1), ("A", 2)]


def test_an_older_trace_is_left_and_named(live) -> None:
    old = live / "trace_w_live.json"
    old.write_text("older")
    with pytest.raises(RuntimeError, match="is of an earlier run") as e:
        _run(_src(), emit_trace=True)
    assert str(old) in str(e.value) and old.read_text() == "older"


@pytest.mark.parametrize("capture", [False, True])
@pytest.mark.parametrize("kw", [dict(signal="false"), dict(action="log_only")])
def test_a_run_no_policy_ended_still_gives_a_signed_trace(live, kw, capture) -> None:
    cap: Any = {} if capture else None
    assert _run(_src(**kw), emit_trace=True, trace_capture=cap)
    d = cap["envelope"] if capture else json.loads(
        (live / "trace_w_live.json").read_text())
    env = TraceEnvelope.model_validate(d)
    assert [x.kind for x in env.events] == ["llm_call", "message"] * 2
    assert verify_trace_signature(env)


def test_without_a_trace_a_stopped_run_still_reports(live) -> None:
    assert _run(_src())
    assert _stops(live) == [("A", 1), ("A", 2)]


def test_the_command_says_so_and_fails(live, capsys) -> None:
    f = live / "p.nous"
    f.write_text(_src())
    args = types.SimpleNamespace(file=str(f), hot=False, mode="live", cycles=1,
                                 budget=0.33, emit_trace=True)
    assert cmd_run(args) == 1
    assert NO_EVENT in capsys.readouterr().err
    assert not (live / "trace_w_live.json").exists()
    args.emit_trace = False
    assert cmd_run(args) == 0


# An event the store refuses --------------------------------------------------

def _lost(path: Path, src: str) -> tuple[Any, list[str], list[str]]:
    """One cycle whose store refuses the audit event and nothing else."""
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(src)), "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    ran: list[str] = []

    async def call(tool: str, kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    rt.sense_executor = types.SimpleNamespace(call=call)
    store = rt.replay_ctx.store
    real = store.append

    def append(**kw: Any) -> Any:
        if kw["kind"] == "governance.intervention":
            raise OSError(28, "disk full")
        return real(**kw)

    store.append = append
    raised = None
    try:
        asyncio.run(rt._runners[0]._instinct.__self__.instinct())
    except (InterventionBlocked, InterventionAborted) as e:
        raised = type(e)
    store.close()
    kinds = [json.loads(x)["kind"] for x in path.read_text().splitlines()]
    return raised, ran, kinds


def _lines(caplog) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.getMessage().startswith("policy ")]


@pytest.mark.parametrize("action,exc", STOPS)
@pytest.mark.parametrize("signal", ["true", BAD])
def test_a_stop_the_store_refused_holds_and_is_logged(
        tmp_path, caplog, action, exc, signal) -> None:
    log = tmp_path / "e.jsonl"
    raised, ran, kinds = _lost(log, _src("sense.invoke", signal, action, SENSE, log))
    assert (raised, ran) == (exc, [])
    assert "governance.intervention" not in kinds
    (line,) = _lines(caplog)
    assert line.levelno == logging.ERROR
    text = line.getMessage()
    for part in (action, "sense.invoke", "soul A", "cycle ", ": P", "disk full",
                 "governance.intervention may not be recorded"):
        assert part in text, part
    assert ("no_such_name" in text) is (signal == BAD)


@pytest.mark.parametrize("signal", ["true", BAD])
def test_a_log_only_the_store_refused_proceeds_and_is_logged(
        tmp_path, caplog, signal) -> None:
    """The store here refuses one event and takes the next. A store whose write
    failed takes none: tests/test_s526_store_broken.py."""
    log = tmp_path / "e.jsonl"
    raised, ran, kinds = _lost(
        log, _src("sense.invoke", signal, "log_only", SENSE, log))
    assert (raised, ran) == (None, ["http_get"])
    assert kinds == ["cycle.start", "sense.invoke", "sense.result", "cycle.end"]
    (line,) = _lines(caplog)
    assert line.levelno == logging.ERROR
    assert "log_only" in line.getMessage() and "disk full" in line.getMessage()


def test_the_line_names_the_engine_that_asked(tmp_path, caplog) -> None:
    from codegen import policy_engine
    from replay_runtime import ReplayContext
    from replay_store import EventStore
    store = EventStore.open(tmp_path / "e.jsonl", mode="record")
    ctx = ReplayContext(store=store, mode="record",
                        intervention_engine=policy_engine(parse_nous(_src())))
    store.close()  # a closed store refuses every event
    with pytest.raises(InterventionBlocked):
        ctx.ask_llm("A", 0, "p", "m", [{"role": "user", "content": "x"}], 0.0,
                    caller="dream")
    (line,) = _lines(caplog)
    assert "dream" in line.getMessage() and "store is closed" in line.getMessage()
    assert "governance.intervention not recorded" in line.getMessage()


def test_the_line_without_a_record_is_as_it_was(caplog) -> None:
    from codegen import policy_engine
    from replay_runtime import ReplayContext
    ctx = ReplayContext(mode="off",
                        intervention_engine=policy_engine(parse_nous(_src())))
    with pytest.raises(InterventionBlocked):
        ctx.ask_llm("A", 3, "p", "m", [{"role": "user", "content": "x"}], 0.0,
                    caller="dream")
    (line,) = _lines(caplog)
    assert line.levelno == logging.WARNING
    assert line.getMessage() == "policy block at llm.request, soul A cycle 3: P"


def test_a_recorded_decision_leaves_no_such_line(tmp_path, caplog) -> None:
    from codegen import policy_engine
    from replay_runtime import ReplayContext
    from replay_store import EventStore
    path = tmp_path / "e.jsonl"
    with caplog.at_level(logging.DEBUG):
        store = EventStore.open(path, mode="record")
        ctx = ReplayContext(store=store, mode="record",
                            intervention_engine=policy_engine(parse_nous(_src())))
        with pytest.raises(InterventionBlocked):
            ctx.ask_llm("A", 0, "p", "m", [{"role": "user", "content": "x"}], 0.0,
                        caller="dream")
        store.close()
    assert not _lines(caplog)
    assert "governance.intervention" in path.read_text()
