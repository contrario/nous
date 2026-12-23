import asyncio
import sys
import types
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from codegen import CodegenSemanticError, assert_no_undefined_names, generate_python
from parser import parse_nous
from typechecker import typecheck_program
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]
GATE = (ROOT / "gate_alpha.nous").read_text(encoding="utf-8")
DEMO = """world Demo { heartbeat = 1s %s }
message Notice { value: %s }
soul Sender {
    mind: local-ollama @ Tier1
    instinct { speak Notice(value: world.%s) }
    heal { on timeout => retry(1, exponential) }
}
"""


def module(text):
    p = parse_nous(text)
    assert validate_program(p).ok and typecheck_program(p).ok
    src = generate_python(p)
    assert_no_undefined_names(src)
    m = types.ModuleType("gate_fixture")
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(sys.modules, m.__name__, m)
        exec(compile(src, "gate_fixture", "exec"), vars(m))
    return m


@pytest.mark.parametrize("literal,kind,value", [
    ('"demo"', "string", "demo"), ("0", "int", 0), ("false", "bool", False),
    ("0.25", "float", 0.25), ('"O\'Neil"', "string", "O'Neil"),
])
def test_config_scalar(literal, kind, value):
    async def check():
        m = module(DEMO % ("key = " + literal, kind, "config.key"))
        rt = m.build_runtime()
        await rt._runners[0]._instinct()
        item = await asyncio.wait_for(rt.channels.receive("Sender_Notice"), 1)
        assert item.value == value and type(item.value) is type(value)
    asyncio.run(check())


@pytest.mark.parametrize("decl,path", [
    ("", "config.missing"), ("key = unknown", "config.key"),
    ("key = 1 + 1", "config.key"), ("key = 1", "config.key.extra"),
    ("key = 1", "other.key"),
])
def test_unsupported_reference_refused_during_generation(decl, path):
    with pytest.raises(CodegenSemanticError, match="world_config"):
        generate_python(parse_nous(DEMO % (decl, "string", path)))


def test_scout_filters_each_row():
    async def check():
        m = module(GATE)
        channels = types.SimpleNamespace(send=AsyncMock())
        owner = m.Soul_Scout(types.SimpleNamespace(channels=channels))
        rows = [dict(pair=k, composite_score=0.8, volume_24h=v) for k,v in (
            ("below",49999), ("equal",50000), ("high",50001), ("ok",60000))]
        async def sense(tool, **kw):
            if tool == "gate_alpha_scan":
                return {"success":True, "data":rows, "count":len(rows)}
            assert tool == "fetch_rsi"
            return {"high":70.0, "ok":69.9}[kw["pair"]]
        owner._sense = sense
        await owner.instinct()
        channels.send.assert_awaited_once()
        route,msg = channels.send.await_args.args
        assert route == "Scout_Signal"
        assert msg.pair == "ok" and msg.source == "Scout" and msg.rsi == 69.9
        assert owner.scan_count == 1
    asyncio.run(check())


@pytest.mark.parametrize("edge,action", [(0.15,"HOLD"), (0.151,"BUY")])
def test_typed_listener_bodies(edge, action):
    async def check():
        m = module(GATE)
        send = AsyncMock()
        rt = types.SimpleNamespace(channels=types.SimpleNamespace(send=send))
        signal = m.Signal(pair="demo", score=0.9, rsi=35.0, source="Scout")
        quant = m.Soul_Quant(rt)
        quant._sense = AsyncMock(return_value={"success":True,"edge":edge,"fraction":0.4})
        await quant._deliver(signal)
        quant._sense.assert_awaited_once_with("calculate_kelly", signal=signal)
        route,decision = send.await_args.args
        assert route == "Quant_Decision" and decision.action == action
        assert decision.size == 0.2 and decision.risk == 1-edge
        hunter = m.Soul_Hunter(rt)
        hunter._sense = AsyncMock()
        await hunter._deliver(decision)
        if action == "BUY":
            hunter._sense.assert_awaited_once_with("execute_paper_trade", decision=decision)
        else:
            hunter._sense.assert_not_awaited()
        monitor = m.Soul_Monitor(rt)
        monitor._sense = AsyncMock()
        await monitor._deliver(signal)
        monitor._sense.assert_awaited_once_with("send_telegram", chat="demo", text="scout signal received")
        assert monitor.alert_count == 1
    asyncio.run(check())


def test_deep_local_channel_is_unambiguous():
    from codegen import NousCodeGen
    program = parse_nous(GATE)
    assert NousCodeGen(program)._find_speak_type(program.souls[0]) == "Signal"
    mixed = GATE.replace('speak Signal(', 'speak Decision(action: "HOLD")\n                    speak Signal(')
    program = parse_nous(mixed)
    assert NousCodeGen(program)._find_speak_type(program.souls[0]) is None


def test_generated_listener_wiring():
    import re
    local = re.sub(r"mind: [^ ]+ @", "mind: local-ollama @", GATE)
    rt = module(local).build_runtime()
    routes = {r.name:r._listen_channel for r in rt._runners if r._delivery is not None}
    assert routes == {"Quant":"Scout_Signal","Monitor":"Scout_Signal","Hunter":"Quant_Decision"}
