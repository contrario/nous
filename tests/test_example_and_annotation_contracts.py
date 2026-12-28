import asyncio
import sys
import typing
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import manifest
import mutation_test_gen
import run_identity
from codegen import generate_python
from cross_world import CrossWorldChecker
from nous_trace import MemoryConsultation
from parser import parse_nous_file
from rekor_anchor import RekorAnchor
from runtime import SoulRunner, SoulWakeStrategy
from typechecker import typecheck_program
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("function", [
    manifest.manifest_json,
    manifest.parse_manifest_json_with_anchor,
    manifest.parse_manifest_json_with_anchor_v2,
    run_identity.build_run_remedy_application,
    run_identity.build_run_consultation,
])
def test_runtime_annotations(function):
    hints = typing.get_type_hints(function)
    if function is manifest.manifest_json:
        assert hints["rekor_anchor"] == RekorAnchor | None
    elif function.__module__ == "manifest":
        assert typing.get_args(hints["return"])[3] == RekorAnchor | None
    else:
        assert hints["base_dir"] is Path
        if function is run_identity.build_run_consultation:
            assert hints["return"] is MemoryConsultation


def generated(name, monkeypatch):
    program = parse_nous_file(ROOT / (name + ".nous"))
    assert validate_program(program).ok
    assert typecheck_program(program).ok
    module = ModuleType("_fixture_" + name)
    monkeypatch.setitem(sys.modules, module.__name__, module)
    exec(generate_python(program), module.__dict__)
    return module


def test_radar_contract():
    checker = CrossWorldChecker()
    for name in ("cross_world_test.nous", "cross_world_command.nous"):
        assert checker.add_file(ROOT / name) is None
    result = checker.check()
    assert result.ok, result.errors
    assert result.cross_listens == result.cross_speaks == 1


@pytest.mark.parametrize("level", ["critical", "normal"])
def test_dispatcher(monkeypatch, level):
    mod = generated("cross_world_command", monkeypatch)
    alert = mod.Alert(level=level, detail="health", source="Watcher")
    channels = SimpleNamespace(receive=AsyncMock(return_value=alert), send=AsyncMock())
    soul = mod.Soul_Dispatcher(SimpleNamespace(channels=channels))
    asyncio.run(soul.instinct())
    channels.receive.assert_awaited_once_with("@Radar::Watcher::Alert")
    if level == "critical":
        channels.send.assert_awaited_once_with(
            "Dispatcher_Response", mod.Response(action="escalate", target="Watcher")
        )
        assert soul.handled == 1
    else:
        channels.send.assert_not_awaited()
        assert soul.handled == 0


@pytest.mark.parametrize("name", ["Soul_Thinker", "Soul_Curator"])
def test_api_error_waits_one_heartbeat(monkeypatch, name):
    mod = generated("noesis_alpha", monkeypatch)
    sleep = AsyncMock()
    monkeypatch.setattr(mod, "asyncio", SimpleNamespace(sleep=sleep))
    soul = getattr(mod, name)(SimpleNamespace())
    assert asyncio.run(soul.heal(Exception("api_error"))) is True
    assert mod.HEARTBEAT_SECONDS == 60
    sleep.assert_awaited_once_with(60)


def test_mutation_artifact():
    source = generate_python(parse_nous_file(ROOT / "mutation_test.nous"))
    assert (ROOT / "mutation_test_gen.py").read_text(encoding="utf-8") == source


def test_mutation_recovery():
    async def exercise():
        call = AsyncMock(side_effect=["corrupt", {"price": " 42 "}])
        send = AsyncMock()
        rt = SimpleNamespace(sense_executor=SimpleNamespace(call=call),
                             channels=SimpleNamespace(send=send))
        soul = mutation_test_gen.Soul_DataMutant(rt)
        runner = SoulRunner("DataMutant", SoulWakeStrategy.HEARTBEAT, soul.instinct, soul.heal)
        errors = []

        async def recover(name, error, context):
            assert name == "DataMutant"
            assert context["cycle_count"] == 0
            send.assert_not_awaited()
            errors.append(error)
            return True, None

        async def backoff(seconds):
            if runner._cycle_count or len(errors) > 1:
                runner._alive = False

        runner._immune_engine = SimpleNamespace(handle_error=recover)
        runner._sleep_or_shutdown = backoff
        await asyncio.wait_for(runner._run_loop(rt.channels), timeout=3)
        assert len(errors) == 1 and isinstance(errors[0], AttributeError)
        assert errors[0].name == "get"
        assert call.await_count == 2 and runner._cycle_count == soul.attempts == 1
        send.assert_awaited_once_with(
            "DataMutant_CleanData", mutation_test_gen.CleanData(key="btc", value=42.0, valid=True)
        )

    asyncio.run(exercise())
