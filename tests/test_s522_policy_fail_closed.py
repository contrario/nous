"""A blocking policy whose signal errors stops the action, and a policy that
no gate evaluates says so (S522).

U1: risk_engine, intervention, replay_runtime. U2: validator PL008 to PL010.
U4: the label nous verify-coverage prints beside its verdict.

# __s522_policy_fail_closed_tests_v1__
"""
from __future__ import annotations

import asyncio
import json
import types
from pathlib import Path
from typing import Any

import pytest

import replay_runtime
from cli_verify_coverage import cmd_verify_coverage
from codegen import generate_python
from intervention import (
    InterventionAborted,
    InterventionBlocked,
    InterventionEngine,
)
from parser import parse_nous
from replay_store import Event
from risk_engine import RiskEngine, RiskRule
from validator import validate_program

REPO = Path(__file__).resolve().parent.parent
BAD = "no_such_name > 1"


def _rule(name: str, predicate: str, kind: str = "sense.invoke",
          extract: str = "") -> RiskRule:
    kinds = (kind,) if kind else ()
    return RiskRule(name=name, description="", kind_filter=kinds,
                    predicate=predicate, weight=1.0, extract=extract)


def _run_sense(tmp_path: Path, engine: Any, times: int = 1
               ) -> tuple[list[str], list[dict[str, Any]], Any]:
    log = tmp_path / "log.jsonl"
    ctx = replay_runtime.build_context("record", str(log))
    ctx.set_intervention_engine(engine)
    ran: list[str] = []

    async def execute() -> str:
        ran.append("x")
        return "ok"

    async def go() -> None:
        for i in range(times):
            await ctx.record_or_replay_sense("S", i, "tool", {"a": 1}, execute)

    raised: Any = None
    try:
        asyncio.run(go())
    except (InterventionBlocked, InterventionAborted) as exc:
        raised = exc
    ctx.store.close()
    events = [json.loads(x) for x in log.read_text().splitlines()]
    return ran, events, raised


def _audit(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [e["data"] for e in events if e["kind"] == "governance.intervention"]


# U1 ------------------------------------------------------------------------

@pytest.mark.parametrize("action,exc", [("block", InterventionBlocked),
                                        ("abort_cycle", InterventionAborted)])
def test_errored_blocking_signal_stops_the_sense(tmp_path, action, exc) -> None:
    eng = InterventionEngine([_rule("P", BAD)], {"P": action})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, exc)
    assert ran == []
    assert [e["kind"] for e in events] == ["governance.intervention"]
    data = _audit(events)[0]
    assert data["action"] == action and data["policies"] == ["P"]
    assert len(data["errors"]) == 1
    assert data["errors"][0].startswith("P: predicate_error=")
    assert "no_such_name" in data["errors"][0]


def test_type_error_in_a_blocking_signal_stops_the_sense(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", "sense > 5")], {"P": "block"})
    ran, _, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionBlocked) and ran == []


def test_errored_extract_of_a_blocking_rule_stops_the_sense(tmp_path) -> None:
    eng = InterventionEngine(
        [_rule("P", "value > 1", extract="data['absent']")], {"P": "block"})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionBlocked) and ran == []
    assert "extract_error" in _audit(events)[0]["errors"][0]


@pytest.mark.parametrize("action", ["log_only", "intervene", "inject_message"])
def test_errored_signal_of_another_action_proceeds_and_is_recorded(
        tmp_path, action) -> None:
    eng = InterventionEngine([_rule("P", BAD)], {"P": action},
                             {"P": {"role": "system", "content": "c"}})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert raised is None and ran == ["x"]
    data = _audit(events)
    assert len(data) == 1
    assert data[0]["policies"] == [] and data[0]["action"] == "log_only"
    assert data[0]["errors"][0].startswith("P: predicate_error=")


def test_errored_inject_policy_injects_nothing(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", BAD, kind="llm.request")],
                             {"P": "inject_message"},
                             {"P": {"role": "system", "content": "c"}})
    ctx = replay_runtime.build_context("record", str(tmp_path / "l.jsonl"))
    ctx.set_intervention_engine(eng)
    messages = [{"role": "user", "content": "q"}]

    async def execute() -> dict[str, Any]:
        return {"text": "t"}

    asyncio.run(ctx.record_or_replay_llm("S", 1, "p", "m", messages, 0.0,
                                         execute))
    ctx.store.close()
    assert messages == [{"role": "user", "content": "q"}]


def test_a_block_beside_an_errored_abort_resolves_to_the_abort(tmp_path) -> None:
    eng = InterventionEngine([_rule("B", "sense == 'tool'"), _rule("A", BAD)],
                             {"B": "block", "A": "abort_cycle"})
    _, events, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionAborted)
    assert _audit(events)[0]["policies"] == ["B", "A"]


def test_a_right_signal_writes_no_errors_key(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", "sense == 'tool'")], {"P": "log_only"})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert raised is None and ran == ["x"]
    assert "errors" not in _audit(events)[0]


def test_a_right_signal_that_is_false_lets_the_sense_run(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", "sense == 'other'")], {"P": "block"})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert raised is None and ran == ["x"] and _audit(events) == []


class _Broken(InterventionEngine):
    def check(self, event: Any) -> Any:
        raise RuntimeError("engine down")


def test_engine_failure_stops_the_action_of_a_blocking_policy(tmp_path) -> None:
    eng = _Broken([_rule("P", "sense == 'other'")], {"P": "block"})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionBlocked) and ran == []
    data = _audit(events)[0]
    assert data["action"] == "block" and data["policies"] == ["P"]
    assert "engine down" in data["errors"][0]


@pytest.mark.parametrize("kind,action", [("sense.invoke", "log_only"),
                                         ("memory.write", "block")])
def test_engine_failure_without_a_blocking_policy_here_proceeds(
        tmp_path, kind, action) -> None:
    eng = _Broken([_rule("P", "True", kind=kind)], {"P": action})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert raised is None and ran == ["x"]
    assert "engine down" in _audit(events)[0]["errors"][0]


def test_a_blocking_policy_with_no_kind_is_a_blocking_policy_here(
        tmp_path) -> None:
    eng = _Broken([_rule("P", "True", kind="")], {"P": "block"})
    ran, _, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionBlocked) and ran == []


def test_engine_failure_beside_an_abort_policy_aborts(tmp_path) -> None:
    eng = _Broken([_rule("B", "False"), _rule("A", "False")],
                  {"B": "block", "A": "abort_cycle"})
    ran, events, raised = _run_sense(tmp_path, eng)
    assert isinstance(raised, InterventionAborted) and ran == []
    assert _audit(events)[0]["policies"] == ["B", "A"]


def test_an_error_beside_an_injection_is_recorded(tmp_path) -> None:
    eng = InterventionEngine(
        [_rule("I", "sense == 'tool'"), _rule("L", BAD)],
        {"I": "inject_message", "L": "log_only"},
        {"I": {"role": "system", "content": "c"}})
    _, events, _ = _run_sense(tmp_path, eng)
    data = _audit(events)[0]
    assert data["policies"] == ["I"] and data["inject_content"] == "c"
    assert data["errors"][0].startswith("L: predicate_error=")


def test_an_error_that_lets_the_action_proceed_is_no_trigger(tmp_path) -> None:
    ctx = replay_runtime.build_context("record", str(tmp_path / "l.jsonl"))
    try:
        ctx.set_intervention_engine(
            InterventionEngine([_rule("P", BAD)], {"P": "log_only"}))
        assert ctx._intervention_check("S", 1, "sense.invoke", {}) is None
    finally:
        ctx.store.close()


def test_a_recorded_error_event_does_not_break_the_replay(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", BAD)], {"P": "log_only"})
    _run_sense(tmp_path, eng, times=2)
    ctx = replay_runtime.build_context("replay", str(tmp_path / "log.jsonl"))

    async def never() -> str:
        raise AssertionError("replay must not execute")

    async def go() -> list[Any]:
        return [await ctx.record_or_replay_sense("S", i, "tool", {"a": 1},
                                                 never) for i in range(2)]

    assert asyncio.run(go()) == ["ok", "ok"]


def test_the_audit_of_a_right_log_only_policy_replays_too(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", "sense == 'tool'")], {"P": "log_only"})
    _run_sense(tmp_path, eng)
    ctx = replay_runtime.build_context("replay", str(tmp_path / "log.jsonl"))

    async def never() -> str:
        raise AssertionError("replay must not execute")

    assert asyncio.run(ctx.record_or_replay_sense("S", 0, "tool", {"a": 1},
                                                  never)) == "ok"


def test_a_recorded_block_is_not_stepped_over_in_replay(tmp_path) -> None:
    eng = InterventionEngine([_rule("P", "cycle == 0")], {"P": "block"})
    log = tmp_path / "log.jsonl"
    ctx = replay_runtime.build_context("record", str(log))
    ctx.set_intervention_engine(eng)

    async def execute() -> str:
        return "ok"

    with pytest.raises(InterventionBlocked):
        asyncio.run(ctx.record_or_replay_sense("S", 0, "tool", {}, execute))
    ctx.set_intervention_engine(None)
    asyncio.run(ctx.record_or_replay_sense("S", 0, "tool", {}, execute))
    ctx.store.close()
    ctx = replay_runtime.build_context("replay", str(log))
    with pytest.raises(replay_runtime.ReplayDivergence):
        asyncio.run(ctx.record_or_replay_sense("S", 0, "tool", {}, execute))


def test_the_offline_report_does_not_count_an_error_as_a_hit() -> None:
    ev = Event(seq_id=0, parent_id=-1, soul="S", cycle=0, kind="sense.invoke",
               timestamp=0.0, data={}, prev_hash="", hash="")
    a = RiskEngine([_rule("P", BAD)]).assess(ev)
    assert a.triggered_rules == () and a.score == 0.0
    assert [n for n, _ in a.errored_rules] == ["P"]
    assert set(a.to_dict()) == {"seq_id", "soul", "cycle", "kind", "score",
                                "triggered_rules", "reasoning"}


# a generated program -------------------------------------------------------

PROGRAM = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 5m
    %s
    policy P {
        kind: "%s"
        signal: %s
        weight: 1.0
        action: %s
    }
}
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    memory { n: int = 0 }
    instinct { let r = sense http_get(url: "http://x") }
    heal { on timeout => retry(2, exponential) }
}
"""
RECORD = """replay {
        enabled: true
        mode: record
        store: jsonl
        path: "%s"
        fsync: every_event
    }"""


def _program(kind: str = "sense.invoke", signal: str = 'sense == "http_get"',
             action: str = "block", replay: str = "") -> Any:
    return parse_nous(PROGRAM % (replay, kind, signal, action))


@pytest.mark.parametrize("signal", ['sense == "http_get"',
                                    'sence == "http_get"'])
def test_a_generated_program_that_records_stops_the_sense(
        tmp_path, signal) -> None:
    prog = _program(signal=signal, replay=RECORD % (tmp_path / "r.jsonl"))
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(prog), "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    ran: list[str] = []

    async def call(tool: str, kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    try:
        rt.sense_executor = types.SimpleNamespace(call=call)
        soul = rt._runners[0]._instinct.__self__
        with pytest.raises(InterventionBlocked):
            asyncio.run(soul._sense("http_get", url="http://x"))
        assert ran == []
    finally:
        rt.replay_ctx.store.close()


# U2 ------------------------------------------------------------------------

def _codes(prog: Any) -> list[str]:
    res = validate_program(prog)
    assert [e.code for e in res.errors if e.code.startswith("PL")] == []
    return sorted(w.code for w in res.warnings if w.code.startswith("PL"))


REC = RECORD % "r.jsonl"


@pytest.mark.parametrize("kw,want", [
    (dict(replay=REC), []),
    (dict(replay=REC, action="abort_cycle"), []),
    (dict(), ["PL010"]),
    (dict(replay=REC.replace("record", "replay")), ["PL010"]),
    (dict(replay=REC.replace("true", "false")), ["PL010"]),
    (dict(replay=REC, signal='sence == "x"'), ["PL009"]),
    (dict(replay=REC, signal='args.get("url") == "x"'), []),
    (dict(replay=REC, signal='len(key) > 3 && soul == "A"'), []),
    (dict(replay=REC, signal='!(sence == "x")'), ["PL009"]),
    (dict(replay=REC, signal='sense == "x" && 3 < sence.a'), ["PL009"]),
    (dict(replay=REC, kind="loan.decision", signal="amount > 5"), ["PL008"]),
    (dict(kind="threshold", signal="amount > 5"), ["PL008"]),
    (dict(replay=REC, kind="llm.request", signal='model == "x"'), ["PL008"]),
    (dict(replay=REC, kind="memory.write", signal='field == "n"'), ["PL008"]),
    (dict(kind="loan.decision", signal="amount > 5", action="log_only"), []),
    (dict(signal='sence == "x"', action="intervene"), []),
])
def test_the_validator_warns_and_never_errors(kw, want) -> None:
    assert _codes(_program(**kw)) == want


def _config_program(value: str, signal: str) -> Any:
    return parse_nous((PROGRAM % (REC, "sense.invoke", signal, "block")).replace(
        "    heartbeat = 5m\n", f"    heartbeat = 5m\n    limit = {value}\n"))


@pytest.mark.parametrize("value", ["5", "2.5", "true", '"abc"'])
def test_a_config_literal_inside_a_call_is_read_too(value) -> None:
    prog = _config_program(value, "len([world.config.limit]) > cycle")
    assert _codes(prog) == []
    prog = _config_program(value, "min(cycle, world.config.limit) == cycle")
    assert _codes(prog) == []


@pytest.mark.parametrize("value", ["5", "2.5", "true", '"abc"'])
def test_a_scalar_of_the_world_config_is_a_literal_in_the_signal(value) -> None:
    prog = _config_program(value, "cycle == world.config.limit")
    assert _codes(prog) == []
    assert "world_config" not in generate_python(prog)


@pytest.mark.parametrize("value,signal,said", [
    ("5", "cycle > world.config.absent", "world.config.absent"),
    ("5 + 1", "cycle > world.config.limit", "world.config.limit"),
])
def test_a_config_reference_that_does_not_generate_is_named(
        value, signal, said) -> None:
    from codegen import CodegenSemanticError
    prog = _config_program(value, signal)
    found = [w for w in validate_program(prog).warnings if w.code == "PL009"]
    assert len(found) == 1 and said in found[0].message
    with pytest.raises(CodegenSemanticError):
        generate_python(prog)


@pytest.mark.parametrize("path,config", [
    ("config.a", {"a": 5}), ("config.a", {"a": '"x"'}), ("config.a", {"a": "x"}),
    ("config.a", {"a": '"'}), ("config.a", {"a": [1]}), ("config.a", {}),
    ("law.a", {"a": 5}), ("a", {"a": 5}), ("config.a.b", {"a": 5}),
    ("config.a.b", {"a.b": 5}), ("config.a", {"a": float("inf")}),
])
def test_the_validator_and_codegen_agree_on_a_config_literal(
        path, config) -> None:
    from codegen import CodegenSemanticError, NousCodeGen
    from intervention import _config_reads_as_literal
    prog = _program()
    prog.world.config = config
    try:
        NousCodeGen(prog)._world_config_literal(path)
        literal = True
    except CodegenSemanticError:
        literal = False
    assert _config_reads_as_literal(path, config) is literal


@pytest.mark.parametrize("signal,name", [
    ({"kind": "world_ref", "path": "cap"}, "world.cap"),
    ({"kind": "message_construct", "type": "Ping", "args": {}}, "Ping"),
])
def test_names_only_the_generated_predicate_reads_are_found(signal, name) -> None:
    from intervention import policy_enforcement
    prog = _program(replay=REC)
    policy = types.SimpleNamespace(action="block", kind="sense.invoke",
                                   signal=signal)
    found = policy_enforcement(policy, prog.world)
    assert [c for c, _ in found] == ["PL009"] and name in found[0][1]


def test_the_warning_names_the_policy_and_the_name() -> None:
    res = validate_program(_program(replay=REC, signal='sence == "x"'))
    w = [x for x in res.warnings if x.code == "PL009"][0]
    assert "sence" in w.message and "P" in w.location
    assert "sense" in w.message and "args" in w.message


def test_a_kindless_policy_is_read_against_every_gate() -> None:
    src = (PROGRAM % (REC, "KIND", 'field == "n"', "block")).replace(
        '        kind: "KIND"\n', "")
    assert _codes(parse_nous(src)) == ["PL009"]


def test_every_blocking_policy_shipped_blocks_or_says_it_does_not() -> None:
    from intervention import policy_enforcement
    said = blocking = 0
    for f in sorted(REPO.rglob("*.nous")):
        text = f.read_text(encoding="utf-8")
        if "policy " not in text:
            continue
        try:
            world = parse_nous(text).world
        except Exception:
            continue
        for p in getattr(world, "policies", None) or []:
            if p.action not in ("block", "abort_cycle"):
                continue
            blocking += 1
            findings = policy_enforcement(p, world)
            res = [w for w in validate_program(parse_nous(text)).warnings
                   if w.code in ("PL008", "PL009", "PL010")
                   and w.location.endswith(" " + p.name)]
            assert len(res) == len(findings), (f.name, p.name)
            said += bool(findings)
    assert blocking >= 6
    assert said >= 5


def test_the_probe_table_is_what_the_runtime_hands_the_engine(tmp_path) -> None:
    from intervention import GATE_PROBES
    seen: dict[str, set[str]] = {}

    class Spy(InterventionEngine):
        def check(self, event: Any) -> Any:
            seen[event.kind] = set(event.data)
            return super().check(event)

    ctx = replay_runtime.build_context("record", str(tmp_path / "p.jsonl"))
    ctx.set_intervention_engine(Spy([_rule("P", "False", kind="")],
                                    {"P": "log_only"}))

    async def execute() -> dict[str, Any]:
        return {"text": "t"}

    asyncio.run(ctx.record_or_replay_sense("S", 1, "t", {}, execute))
    asyncio.run(ctx.record_or_replay_llm("S", 1, "p", "m", [], 0.0, execute))
    ctx.record_memory_write("S", 1, "f", 0, 1)
    ctx.store.close()
    assert seen == {k: set(v) for k, v in GATE_PROBES.items()}


# U4 ------------------------------------------------------------------------

def _coverage(path: Path, threshold: str, capsys) -> tuple[int, str]:
    rc = cmd_verify_coverage(types.SimpleNamespace(
        file=str(path), threshold=threshold, timeout_ms=30000))
    return rc, capsys.readouterr().out


@pytest.mark.parametrize("name,threshold,policies", [
    ("aml_transaction_governance.nous", "amount > 10000",
     ["BlockVeryLargeTransfer", "AbortHighRiskBand"]),
    ("loan_approval.nous", "debt_ratio >= 40",
     ["RejectHighDebtRatio", "RejectLowCreditScore"]),
])
def test_a_proven_net_that_no_gate_runs_says_declared_only(
        name, threshold, policies, capsys) -> None:
    pytest.importorskip("z3")
    rc, out = _coverage(REPO / name, threshold, capsys)
    assert rc == 0 and "PROVEN" in out
    lines = [x for x in out.splitlines() if "DECLARED ONLY" in x]
    assert [x.split()[1].rstrip(":") for x in lines] == policies
    assert "ENFORCEABLE" not in out


def test_a_refuted_net_carries_the_label_too(tmp_path, capsys) -> None:
    pytest.importorskip("z3")
    f = tmp_path / "f.nous"
    f.write_text(PROGRAM % ("", "threshold", "amount > 100", "block"))
    rc, out = _coverage(f, "amount > 50", capsys)
    assert rc == 1 and "REFUTED" in out and "policy P: DECLARED ONLY" in out


def test_an_enforceable_policy_is_labelled_so(tmp_path, capsys) -> None:
    pytest.importorskip("z3")
    f = tmp_path / "f.nous"
    f.write_text(PROGRAM % (REC, "sense.invoke", "cycle > 100", "block"))
    rc, out = _coverage(f, "cycle > 100", capsys)
    assert rc == 0 and "policy P: ENFORCEABLE" in out
    assert "DECLARED ONLY" not in out
