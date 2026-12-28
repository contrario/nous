import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from codegen import generate_python
from multiworld import MultiWorldRunner, run_multi
from parser import parse_nous_file
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]


def pair(tmp_path, *, sender=True, receiver=True, edit=lambda code: code):
    runner = MultiWorldRunner()
    for enabled, name in [(receiver, "cross_world_command"), (sender, "cross_world_test")]:
        if enabled:
            path = ROOT / (name + ".nous")
            program = parse_nous_file(path)
            assert validate_program(program).ok
            code = generate_python(program)
            runner.add_world(tmp_path / path.name, edit(code) if name == "cross_world_command" else code, program.world.name)
    return runner


def test_generated_pair(tmp_path):
    async def exercise():
        runner = pair(tmp_path)
        delivered = asyncio.Event()
        entries = []

        async def log(entry):
            entries.append(entry)
            delivered.set()

        check = AsyncMock(return_value=SimpleNamespace(is_critical=True, message="test"))
        runner.register_sense("Radar", "check_health", check)
        runner.register_sense("Command", "write_log", log)
        task = asyncio.create_task(runner.run_all())
        try:
            await asyncio.wait_for(delivered.wait(), 3)
        finally:
            await runner.shutdown()
            results = await asyncio.wait_for(task, 3)
        assert set(results) == {"Command", "Radar"}
        assert all(status.startswith("OK") for status in results.values())
        check.assert_awaited_once()
        assert entries == ["escalate"]
        command, radar = runner.worlds
        assert command.runtime.channels is not radar.runtime.channels
        assert [r._cycle_count for r in command.runtime._runners] == [1, 1]
        assert [r._claims for r in command.runtime._runners] == [1, 1]
        assert not list(tmp_path.iterdir())

    asyncio.run(exercise())


@pytest.mark.parametrize("kwargs", [
    {"sender": False}, {"receiver": False},
    {"edit": lambda s: s.replace("Radar", "Elsewhere")},
    {"edit": lambda s: s.replace("Watcher", "Other")},
    {"edit": lambda s: s.replace("('level', 'string'", "('level', 'int'")},
])
def test_bad_routes_never_start(tmp_path, kwargs):
    runner = pair(tmp_path, **kwargs)
    with pytest.raises(ValueError, match="route|contract"):
        asyncio.run(asyncio.wait_for(runner.run_all(), 2))
    assert all(not w.runtime._runner_group for w in runner.worlds)
    assert not list(tmp_path.iterdir())


def test_duplicate_world(tmp_path):
    runner = pair(tmp_path)
    with pytest.raises(ValueError, match="Duplicate"):
        runner.add_world(tmp_path / "extra.nous", "", "Radar")


def test_legacy_and_no_file_overwrite(tmp_path):
    path = tmp_path / "one.nous"
    existing = tmp_path / "one.One.gen.py"
    existing.write_text("keep")
    runner = MultiWorldRunner()
    runner.add_world(path, "async def run_world(): pass", "One")
    assert asyncio.run(runner.run_all())["One"].startswith("OK")
    assert existing.read_text() == "keep"


def test_incomplete_batch_is_error(tmp_path):
    result = asyncio.run(run_multi([ROOT / "cross_world_test.nous", tmp_path / "missing.nous"],
                                    generate_python, parse_nous_file, validate_program))
    assert result == 1


def test_handler_failure_terminates_batch(tmp_path):
    runner = pair(tmp_path)
    check = AsyncMock(side_effect=ValueError("test handler failed"))
    runner.register_sense("Radar", "check_health", check)
    with pytest.raises(ExceptionGroup):
        asyncio.run(asyncio.wait_for(runner.run_all(), 2))
    check.assert_awaited_once()
    assert all(w.runtime._runner_group is None for w in runner.worlds)


def test_typed_route_and_isolation(tmp_path):
    async def exercise():
        runner = pair(tmp_path)
        command, radar = runner.worlds
        route = ("Command", "Watcher", "Alert")
        try:
            for w in runner.worlds:
                w.load_module()
            src = radar.runtime.channels
            dst = command.runtime.channels
            message = radar.module.Alert(level="critical", source="Watcher", detail="test")
            with pytest.raises(RuntimeError, match="Unbound"):
                await src.send_cross(route, message)
            await runner.bus.connect(runner.worlds)
            with pytest.raises(TypeError):
                await src.send_cross(route, command.module.Alert(**message.model_dump()))
            for bad in [("Other", "Watcher", "Alert"), ("Command", "Other", "Alert")]:
                with pytest.raises(RuntimeError, match="Unbound"):
                    await src.send_cross(bad, message)
            await dst.send("Watcher_Alert", "local")
            await src.send_cross(route, message)
            message.detail = "changed"
            parcel = await dst.receive("@Radar::Watcher::Alert", timeout=1)
            assert type(parcel) is command.module.Alert and parcel.detail == "test"
            assert await dst.receive("Watcher_Alert", timeout=1) == "local"
            assert (await dst.get("@Radar::Watcher::Alert")).pending == 0
        finally:
            for w in runner.worlds:
                w.cleanup()

    asyncio.run(exercise())


def test_idle_shutdown_and_signal_ownership(tmp_path, monkeypatch):
    async def exercise():
        runner = pair(tmp_path)
        ready = asyncio.Event()
        loop = asyncio.get_running_loop()
        monkeypatch.setattr(loop, "add_signal_handler",
                            lambda *args: pytest.fail("child runtime installed a signal handler"))

        async def check():
            ready.set()
            return SimpleNamespace(is_critical=False, message="fine")

        write = AsyncMock()
        runner.register_sense("Radar", "check_health", check)
        runner.register_sense("Command", "write_log", write)
        task = asyncio.create_task(runner.run_all())
        await asyncio.wait_for(ready.wait(), 2)
        with pytest.raises(RuntimeError, match="already active"):
            await runner.run_all()
        await runner.shutdown()
        await asyncio.wait_for(task, 2)
        write.assert_not_awaited()
        assert not runner.worlds[1].runtime.channels._cross_routes

    asyncio.run(exercise())
