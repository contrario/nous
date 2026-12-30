"""A declared block stops the action whether or not the run is recorded, and
ends the cycle, not the soul (S525, ruling R1).

# __s525_policy_gate_tests_v1__
"""
from __future__ import annotations

import asyncio
import json
import logging
import types
from pathlib import Path
from typing import Any

import httpx
import pytest

import replay_runtime
from cli import cmd_compile
from codegen import generate_python, policy_engine
from compiled_trace import CompiledTraceError, run_compiled_with_trace
from intervention import (
    InterventionAborted,
    InterventionBlocked,
    InterventionEngine,
    InterventionError,
)
from parser import parse_nous
from risk_engine import RiskRule
from validator import validate_program

SRC = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = 1s
    %(replay)s
    %(policy)s
}
message M { v: int }
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    memory { n: int = 0
        seen: int = 0
        items: list = [] }
    instinct { %(instinct)s }
    heal { on timeout => retry(2, exponential) }
    %(extra)s
}
%(top)s
"""
SENSE = 'let r = sense http_get(url: "http://x")'
TOPOLOGY = 'topology { s1: "127.0.0.1" { souls: [A]\n port: 9100 } }'
DREAM = ("dream_system { enabled: true\n trigger_idle_sec: 1\n"
         " dream_mind: deepseek-r1 @ Tier1 }")


def _src(kind: str = "sense.invoke", signal: str = "true",
         action: str = "block", instinct: str = SENSE, log: Any = None,
         extra: str = "", top: str = "", policy: Any = None) -> str:
    replay = "" if log is None else (
        "replay { enabled: true\n mode: record\n store: jsonl\n"
        f' path: "{log}"\n fsync: every_event }}')
    if policy is None:
        k = f'kind: "{kind}"\n' if kind else ""
        policy = f"policy P {{ {k} signal: {signal}\n weight: 1.0\n action: {action} }}"
    return SRC % dict(replay=replay, policy=policy, instinct=instinct,
                      extra=extra, top=top)


def _runtime(src: str) -> tuple[Any, Any, list[str]]:
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(src)), "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    ran: list[str] = []

    async def call(tool: str, kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    rt.sense_executor = types.SimpleNamespace(call=call)
    return rt, rt._runners[0]._instinct.__self__, ran


def _close(rt: Any) -> None:
    if rt.replay_ctx.store is not None:
        rt.replay_ctx.store.close()


def _events(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text().splitlines()]


@pytest.fixture
def sent(monkeypatch) -> list[dict[str, Any]]:
    """Every model request that would leave; none does."""
    out: list[dict[str, Any]] = []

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
            out.append({"url": url, **k["json"]})
            return Resp()

    monkeypatch.setattr(httpx, "AsyncClient", Client)
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "not-a-key")
    return out


# The gates, recorded or not --------------------------------------------------

@pytest.mark.parametrize("action,exc", [("block", InterventionBlocked),
                                        ("abort_cycle", InterventionAborted)])
@pytest.mark.parametrize("top", ["", TOPOLOGY])
@pytest.mark.parametrize("record", [False, True])
def test_a_blocked_sense_does_not_run(tmp_path, action, exc, top, record) -> None:
    log = tmp_path / "r.jsonl" if record else None
    rt, soul, ran = _runtime(_src(action=action, log=log, top=top))
    with pytest.raises(exc):
        asyncio.run(soul.instinct())
    assert ran == []
    _close(rt)


def test_a_sense_that_no_policy_blocks_runs(tmp_path) -> None:
    rt, soul, ran = _runtime(_src(signal='sense == "other"'))
    asyncio.run(soul.instinct())
    assert ran == ["http_get"]


def test_a_stop_without_a_record_leaves_a_log_line(caplog) -> None:
    rt, soul, _ = _runtime(_src())
    with caplog.at_level(logging.WARNING, "nous.replay_runtime"):
        with pytest.raises(InterventionBlocked):
            asyncio.run(soul.instinct())
    assert [r.getMessage() for r in caplog.records] == [
        "policy block at sense.invoke, soul A cycle 1: P"]


def test_arguments_json_cannot_hold_are_asked_about_all_the_same() -> None:
    ctx = replay_runtime.build_context("off")
    seen: list[Any] = []

    class Spy(InterventionEngine):
        def check(self, event: Any) -> Any:
            seen.append(event.data)
            return super().check(event)

    ctx.set_intervention_engine(Spy([RiskRule(
        name="P", description="", kind_filter=(), predicate="False",
        weight=1.0)], {"P": "block"}))
    value = object()

    async def execute() -> str:
        return "ok"

    assert asyncio.run(ctx.record_or_replay_sense(
        "S", 1, "t", {"a": value}, execute)) == "ok"
    assert seen == [{"sense": "t", "args": {"a": value}, "key": ""}]


@pytest.mark.parametrize("record", [False, True])
def test_a_blocked_memory_write_is_not_made(tmp_path, record) -> None:
    log = tmp_path / "r.jsonl" if record else None
    rt, soul, _ = _runtime(_src(
        "memory.write", 'field == "n" && new == 7 && old == 0', log=log,
        instinct="remember seen = 3\n remember n = 7"))
    with pytest.raises(InterventionBlocked):
        asyncio.run(soul.instinct())
    assert (soul.seen, soul.n) == (3, 0)
    _close(rt)


@pytest.mark.parametrize("record", [False, True])
def test_a_blocked_append_leaves_the_list_and_a_free_one_keeps_it(
        tmp_path, record) -> None:
    log = tmp_path / "r.jsonl" if record else None
    rt, soul, _ = _runtime(_src(
        "memory.write", "len(new) > 2", log=log,
        instinct="remember items += [1, 2]"))
    before = soul.items
    asyncio.run(soul.instinct())
    assert soul.items is before and before == [1, 2]
    with pytest.raises(InterventionBlocked):
        asyncio.run(soul.instinct())
    assert soul.items is before and before == [1, 2]
    _close(rt)
    if record:
        writes = [e["data"] for e in _events(log) if e["kind"] == "memory.write"]
        assert writes == [{"field": "items", "old": [], "new": [1, 2]}]


def test_the_cycle_a_signal_reads_moves_without_a_record() -> None:
    rt, soul, ran = _runtime(_src(signal="cycle > 2"))
    asyncio.run(soul.instinct())
    asyncio.run(soul.instinct())
    with pytest.raises(InterventionBlocked):
        asyncio.run(soul.instinct())
    assert ran == ["http_get"] * 2


def test_a_cycle_count_the_program_owns_is_not_moved() -> None:
    src = _src(signal="false", instinct="remember cycle_count += 1").replace(
        "n: int = 0", "cycle_count: int = 0")
    rt, soul, _ = _runtime(src)
    asyncio.run(soul.instinct())
    assert soul.cycle_count == 1


# The engines that call a model -----------------------------------------------

def _dream(rt: Any) -> Any:
    engine = rt._dream_engine
    return engine._call_dream_llm(engine._configs["A"], "q", "A")


@pytest.mark.parametrize("record", [False, True])
def test_a_blocked_dream_calls_no_model(tmp_path, sent, record) -> None:
    log = tmp_path / "r.jsonl" if record else None
    rt, _, _ = _runtime(_src("llm.request", 'provider == "deepseek"',
                             log=log, extra=DREAM))
    with pytest.raises(InterventionBlocked):
        asyncio.run(_dream(rt))
    assert sent == []
    _close(rt)
    if record:
        assert [e["data"]["caller"] for e in _events(log)] == ["dream"]


def test_a_dream_is_not_blocked_by_another_provider_and_goes_out(sent) -> None:
    rt, _, _ = _runtime(_src("llm.request", 'provider == "openai"', extra=DREAM))
    assert asyncio.run(_dream(rt)) == "x"
    assert [m["messages"] for m in sent] == [[{"role": "user", "content": "q"}]]


def test_an_injected_message_reaches_the_dream(sent) -> None:
    policy = ('policy P { kind: "llm.request"\n signal: true\n weight: 1.0\n'
              ' action: inject_message\n inject_as: system\n message: "be brief" }')
    rt, _, _ = _runtime(_src(policy=policy, extra=DREAM))
    asyncio.run(_dream(rt))
    assert sent[0]["messages"] == [{"role": "system", "content": "be brief"},
                                   {"role": "user", "content": "q"}]


@pytest.mark.parametrize("action", ["block", "inject_message"])
def test_an_unrecorded_call_asks_like_a_recorded_one(action) -> None:
    ctx = replay_runtime.build_context("off")
    ctx.set_intervention_engine(InterventionEngine(
        [RiskRule(name="P", description="", kind_filter=("llm.request",),
                  predicate="True", weight=1.0)], {"P": action},
        {"P": {"role": "system", "content": "c"}}))
    messages = [{"role": "user", "content": "q"}]
    got: list[Any] = []

    async def execute() -> dict[str, Any]:
        got.append(list(messages))
        return {"text": "t"}

    call = ctx.record_or_replay_llm("S", 1, "p", "m", messages, 0.0, execute)
    if action == "block":
        with pytest.raises(InterventionBlocked):
            asyncio.run(call)
        assert got == []
    else:
        asyncio.run(call)
        assert got == [[{"role": "system", "content": "c"},
                        {"role": "user", "content": "q"}]]


def test_a_dream_is_not_the_parent_of_what_the_cycle_records(
        tmp_path, sent) -> None:
    log = tmp_path / "r.jsonl"
    rt, _, _ = _runtime(_src("llm.request", "true", log=log, extra=DREAM))
    ctx = rt.replay_ctx
    ctx.record_cycle_start("A", 1)
    with pytest.raises(InterventionBlocked):
        asyncio.run(_dream(rt))
    ctx.record_memory_write("A", 1, "n", 0, 1)
    _close(rt)
    start, _, write = _events(log)
    assert write["parent_id"] == start["seq_id"]


@pytest.mark.parametrize("custom", [False, True])
def test_a_blocked_immune_engine_calls_no_model(sent, custom) -> None:
    rt, _, _ = _runtime(_src("llm.request", "true",
                             extra="immune_system { adaptive_recovery: true }"))
    engine = rt._immune_engine
    called: list[str] = []

    async def caller(soul_name: str, prompt: str) -> str:
        called.append(prompt)
        return ""

    if custom:
        engine._llm_caller = caller
    ok, _ = asyncio.run(engine.handle_error("A", KeyError("odd one"), {}))
    assert not ok and sent == [] and called == []


def test_a_stopped_dream_does_not_make_a_replay_diverge(tmp_path, sent) -> None:
    log = tmp_path / "r.jsonl"
    src = _src("llm.request", "true", log=log, extra=DREAM,
               instinct="remember n = 1\n remember seen = 2")
    rt, soul, _ = _runtime(src)

    async def go() -> None:
        with pytest.raises(InterventionBlocked):
            await _dream(rt)
        await soul.instinct()

    asyncio.run(go())
    _close(rt)
    rt2, soul2, _ = _runtime(src.replace("mode: record", "mode: replay"))
    asyncio.run(soul2.instinct())
    assert (soul2.n, soul2.seen) == (1, 2)
    with pytest.raises(InterventionBlocked):
        asyncio.run(_dream(rt2))
    assert sent == []
    _close(rt2)


# After a stop ----------------------------------------------------------------

def _run_for(rt: Any, seconds: float) -> int:
    runner = rt._runners[0]
    runner._heartbeat = 0.05
    calls: list[int] = []
    inner = runner._instinct

    async def counted() -> None:
        calls.append(1)
        await inner()

    runner._instinct = counted
    runner._immune_engine = rt._immune_engine

    async def go() -> None:
        try:
            await asyncio.wait_for(runner.run(rt.channels), seconds)
        except asyncio.TimeoutError:
            pass

    asyncio.run(go())
    return len(calls)


@pytest.mark.parametrize("action", ["block", "abort_cycle"])
@pytest.mark.parametrize("extra", ["", "immune_system { adaptive_recovery: true }"])
def test_the_soul_wakes_again_and_the_action_stays_stopped(
        sent, action, extra) -> None:
    rt, _, ran = _runtime(_src(action=action, extra=extra))
    calls = _run_for(rt, 0.5)
    assert 3 <= calls <= 12, calls  # one a heartbeat, not a spin
    assert rt._runners[0]._alive and ran == [] and sent == []


def test_a_heal_rule_does_not_take_a_stop() -> None:
    src = _src().replace("on timeout => retry(2, exponential)",
                         "on intervention => retry(3, exponential)")
    rt, soul, ran = _runtime(src)
    healed: list[Any] = []

    async def heal(error: Exception) -> bool:
        healed.append(error)
        return True

    rt._runners[0]._heal = heal
    _run_for(rt, 0.2)
    assert healed == [] and ran == []


def test_an_ordinary_error_still_goes_to_heal() -> None:
    rt, _, _ = _runtime(_src(signal="false"))

    async def broken(tool: str, kwargs: Any) -> str:
        raise KeyError("x")

    rt.sense_executor = types.SimpleNamespace(call=broken)
    assert _run_for(rt, 0.3) == 1
    assert not rt._runners[0]._alive


# A program does not start without its policies -------------------------------

def test_a_runtime_that_cannot_ask_does_not_start(monkeypatch) -> None:
    import runtime
    monkeypatch.setattr(runtime.NousRuntime, "_build_replay_ctx",
                        staticmethod(lambda cfg: types.SimpleNamespace(mode="off")))
    with pytest.raises(AttributeError):
        _runtime(_src())
    _runtime(_src(policy=""))


def test_a_program_without_policies_generates_no_gate() -> None:
    code = generate_python(parse_nous(_src(policy="", instinct="remember n += 1")))
    for word in ("replay_ctx", "_nous_copy", "self.cycle_count += 1", "RiskRule"):
        assert word not in code


# nous run --mode live --------------------------------------------------------

class _Tier:
    available = True
    is_free = True
    name = "T1"
    model = "m-1"

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def call(self, system: str, user: str) -> dict[str, Any]:
        self.calls.append((system, user))
        return {"success": True, "text": "t", "cost": 0.0}


def _nous_run(monkeypatch, tmp_path, src: str, mode: str = "live") -> tuple[Any, Any]:
    import nous_ast_runner
    import nous_runtime
    tier = _Tier()
    monkeypatch.setattr(nous_runtime, "RUNTIME_TIERS", [tier])
    monkeypatch.setenv("NOUS_TRACE_DIR", str(tmp_path))
    monkeypatch.setattr(nous_ast_runner, "_extract_heartbeat", lambda w: 0)
    asyncio.run(nous_ast_runner.execute_program(parse_nous(src), mode=mode,
                                                max_cycles=2))
    rlog = json.loads(next(tmp_path.glob(f"runtime_*_{mode}.json")).read_text())
    return tier, [e for e in rlog if e["type"] == "policy_stop"]


def test_nous_run_live_asks_before_the_model(monkeypatch, tmp_path) -> None:
    tier, stops = _nous_run(monkeypatch, tmp_path, _src(
        "llm.request", 'model == "m-1" && cycle == 1'))
    assert len(tier.calls) == 1
    assert [(s["soul"], s["cycle"], s["policies"], s["action"])
            for s in stops] == [("A", 1, ["P"], "block")]


def test_nous_run_live_sends_the_injected_message(monkeypatch, tmp_path) -> None:
    policy = ('policy P { kind: "llm.request"\n signal: true\n weight: 1.0\n'
              ' action: inject_message\n inject_as: %s\n message: "be brief" }')
    tier, _ = _nous_run(monkeypatch, tmp_path, _src(policy=policy % "system"))
    assert all(s.startswith("be brief\nYou are A") for s, _ in tier.calls)
    tier, _ = _nous_run(monkeypatch, tmp_path, _src(policy=policy % "user"))
    assert all(u.startswith("be brief\n") for _, u in tier.calls)


def test_a_stopped_listener_does_not_end_the_run(monkeypatch, tmp_path) -> None:
    src = _src("llm.request", 'soul == "B"', instinct="speak M(v: 1)", top=(
        "soul B { mind: deepseek-r1 @ Tier1\n instinct { let m = listen A::M }\n"
        " heal { on timeout => retry(2, exponential) } }\n"
        "nervous_system { A -> B }"))
    import nous_ast_runner
    monkeypatch.setattr(nous_ast_runner.NousRuntime, "listen",
                        lambda self, soul, ch, timeout=0: asyncio.sleep(0, "m"))
    tier, stops = _nous_run(monkeypatch, tmp_path, src)
    assert len(tier.calls) == 2  # A, in both cycles
    assert [(s["soul"], s["cycle"]) for s in stops] == [("B", 1), ("B", 2)]


def test_a_dry_run_builds_no_engine(monkeypatch, tmp_path) -> None:
    import codegen
    monkeypatch.setattr(codegen, "policy_engine", None)
    _nous_run(monkeypatch, tmp_path, _src("llm.request"), "dry-run")
    with pytest.raises(TypeError):
        _nous_run(monkeypatch, tmp_path, _src("llm.request"))


def test_a_dry_run_evaluates_no_signal(monkeypatch, tmp_path) -> None:
    import risk_engine

    def never(*a: Any) -> Any:
        raise AssertionError("a dry run evaluated a signal")

    monkeypatch.setattr(risk_engine, "_safe_eval", never)
    tier, stops = _nous_run(monkeypatch, tmp_path, _src("llm.request"), "dry-run")
    assert tier.calls == [] and stops == []


@pytest.mark.parametrize("policy", [
    'policy P { kind: "sense.invoke"\n signal: args.get("url") == "x"\n weight: 2.5\n'
    ' window: 3\n action: block\n description: "d" }',
    'policy P { signal: true\n weight: 1.0\n action: inject_message\n'
    ' inject_as: user\n message: "m" }',
])
def test_the_engine_of_a_program_is_the_generated_one(policy) -> None:
    prog = parse_nous(_src(policy=policy))
    rt, _, _ = _runtime(_src(policy=policy))
    assert (policy_engine(prog).declaration()
            == rt.replay_ctx._intervention_engine.declaration())
    assert policy_engine(parse_nous(_src(policy=""))) is None


# What is said ----------------------------------------------------------------

def _codes(src: str) -> list[str]:
    res = validate_program(parse_nous(src))
    return sorted(w.code for w in res.warnings if w.code.startswith("PL"))


@pytest.mark.parametrize("kw,want", [
    (dict(log="r.jsonl"), []),
    (dict(), ["PL010"]),
    (dict(log="r.jsonl", top=TOPOLOGY), ["PL010"]),
    (dict(kind="memory.write", log="r.jsonl"), []),
    (dict(kind="llm.request", log="r.jsonl"), []),
    (dict(kind="other", log="r.jsonl"), ["PL008"]),
    (dict(kind="", log="r.jsonl", instinct="speak M(v: 1)"), ["PL011"]),
    (dict(kind="", log="r.jsonl", instinct="if true { speak M(v: 1) }"), ["PL011"]),
    (dict(kind="", log="r.jsonl"), []),
    (dict(kind="", action="log_only", instinct="speak M(v: 1)"), []),
])
def test_the_validator_names_what_is_left(kw, want) -> None:
    assert _codes(_src(**kw)) == want


def test_no_trace_is_signed_of_a_run_a_policy_ended() -> None:
    def bounded(src: str) -> str:
        return src.replace("heartbeat = 1s", "heartbeat = 1s\n    cost_cap: 1.00 USD\n"
                           "    max_ticks: 1").replace(
            "    senses:", "    tokens: input = 100 output = 100\n    senses:").replace(
            "deepseek-r1", "claude-haiku-4-5")

    with pytest.raises(CompiledTraceError, match="no event for a policy decision"):
        run_compiled_with_trace(bounded(_src()), max_cycles=1)
    assert run_compiled_with_trace(bounded(_src(
        signal="false", instinct="remember n = 1")), max_cycles=1).events


def test_the_javascript_target_says_it_has_no_gate(tmp_path, capsys) -> None:
    f = tmp_path / "p.nous"
    for action, said in (("block", True), ("log_only", False)):
        f.write_text(_src(action=action))
        assert cmd_compile(types.SimpleNamespace(
            file=str(f), output=str(tmp_path / "p.mjs"), target="js")) == 0
        assert ("the JavaScript target has no gate" in capsys.readouterr().err) is said


def test_every_stop_is_an_intervention_error() -> None:
    assert issubclass(InterventionBlocked, InterventionError)
    assert issubclass(InterventionAborted, InterventionError)
