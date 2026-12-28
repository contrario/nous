"""S522: a listener acts on the message that woke it.

On 14.0.0 the runner took a message to wake the soul and dropped it; the
instinct's own listen then took the next one, so a listener acted on every
second message. PR 3 mended one shape of listener. These tests hold every
shape a program can take on one machine.  # __s522_wake_message_tests_v1__
"""
from __future__ import annotations

import asyncio
import logging
import types
from typing import Any

import pytest

from codegen import generate_python
from parser import parse_nous
from runtime import ChannelRegistry, SoulRunner, SoulWakeStrategy

VALUES = [1, 2, 4, 8, 16, 32]
CHANNEL = "Src_Note"

SRC = """soul %s {
    mind: deepseek-flash @ Tier3
    instinct { speak Note(n: 0) }
    heal { on timeout => retry(1, exponential) }
}
"""
RECORD = """replay {
        enabled: true
        mode: record
        path: "%s"
    }
    policy P {
        kind: "sense.invoke"
        signal: sense == "http_get"
        weight: 1.0
        action: block
    }"""
MOOD = "emotions { enabled: true }"


def _source(world: str = "", soul: str = "", before: str = "",
            second: bool = False) -> str:
    return "\n".join([
        "world Wake {\n    law CostCeiling = $0.10 per cycle\n"
        "    heartbeat = 1s\n    %s\n}" % world,
        "message Note { n: int }",
        SRC % "Src", SRC % "Other" if second else "",
        "soul Dst {\n    mind: deepseek-flash @ Tier3\n"
        "    memory { got: int = 0\n total: int = 0 }\n    %s\n"
        "    instinct {\n        %s\n        let x = listen Src::Note\n"
        "        remember got += 1\n        remember total += x.n\n    }\n"
        "    heal { on timeout => retry(1, exponential) }\n}" % (soul, before),
        "nervous_system {\n    Src -> Dst\n    %s\n}"
        % ("Other -> Dst" if second else ""),
    ])


def _drive(source: str) -> tuple[bool, int, int, int]:
    """(PR 3's delivery in use, messages acted on, their sum, taken)."""
    mod = types.ModuleType("generated_wake")
    exec(compile(generate_python(parse_nous(source)), "g", "exec"),
         mod.__dict__)

    async def go() -> tuple[bool, int, int, int]:
        rt = mod.build_runtime()
        try:
            runner = next(r for r in rt._runners if r.name == "Dst")
            soul = runner._instinct.__self__
            ch = await rt.channels.get(CHANNEL)
            for n in VALUES:
                await ch.send(mod.Note(n=n))
            await _run(runner, rt.channels, lambda: not ch.pending)
            return (runner._delivery is not None, soul.got, soul.total,
                    ch._total_received)
        finally:
            if rt.replay_ctx.store is not None:
                rt.replay_ctx.store.close()

    return asyncio.run(go())


async def _run(runner: SoulRunner, channels: Any, done: Any) -> None:
    task = asyncio.create_task(runner.run(channels))
    for _ in range(400):
        await asyncio.sleep(0.005)
        if done():
            break
    await asyncio.sleep(0.02)
    runner.stop()
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


@pytest.mark.parametrize("shape,delivery", [
    ("plain", True), ("recorded", False), ("emotions", False),
    ("two_sources", False), ("not_first", False),
])
def test_every_message_is_acted_on_once(tmp_path, shape, delivery) -> None:
    source = _source(**{
        "plain": {},
        "recorded": {"world": RECORD % (tmp_path / "log.jsonl").as_posix()},
        "emotions": {"soul": MOOD},
        "two_sources": {"second": True},
        "not_first": {"before": "let k = 1"},
    }[shape])
    assert _drive(source) == (delivery, len(VALUES), sum(VALUES), len(VALUES))


def _runner(instinct: Any, name: str = "Dst") -> SoulRunner:
    async def heal(exc: Exception) -> bool:
        return True
    return SoulRunner(name, SoulWakeStrategy.LISTENER, instinct, heal,
                      listen_channel=CHANNEL, heartbeat_seconds=0.05)


async def _filled(*names: str) -> tuple[ChannelRegistry, Any]:
    channels = ChannelRegistry()
    for name in names or (CHANNEL,):
        for n in VALUES:
            await channels.send(name, (name, n) if names else n)
    return channels, await channels.get(CHANNEL)


def test_a_second_listen_takes_the_next_message() -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        seen: list[Any] = []

        async def instinct() -> None:
            seen.append((await channels.receive(CHANNEL),
                         await channels.receive(CHANNEL)))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen
    assert asyncio.run(go()) == [(1, 2), (4, 8), (16, 32)]


def test_a_listen_on_another_channel_is_not_given_the_message() -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled(CHANNEL, "Other_Note")
        seen: list[Any] = []

        async def instinct() -> None:
            seen.append(await channels.receive("Other_Note"))
            seen.append(await channels.receive(CHANNEL))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen
    want = [(name, n) for n in VALUES for name in ("Other_Note", CHANNEL)]
    assert asyncio.run(go()) == want


def test_a_listen_on_another_registry_is_not_given_the_message() -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        other = ChannelRegistry()
        await other.send(CHANNEL, "other")
        seen: list[Any] = []

        async def instinct() -> None:
            seen.append(await other.receive(CHANNEL, timeout=0.01))
            seen.append(await channels.receive(CHANNEL))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen[:4]
    assert asyncio.run(go()) == ["other", 1, None, 2]


def test_a_message_the_instinct_did_not_read_is_said_and_not_kept(
        caplog) -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        seen: list[Any] = []
        cycles = iter(range(100))

        async def instinct() -> None:
            if next(cycles) % 2:
                seen.append(await channels.receive(CHANNEL))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen
    with caplog.at_level(logging.WARNING, logger="nous.runtime"):
        assert asyncio.run(go()) == [2, 8, 32]
    said = [r.getMessage() for r in caplog.records
            if "did not read" in r.getMessage()]
    assert len(said) == 3 and CHANNEL in said[0] and "Dst" in said[0]


def test_an_instinct_that_raises_before_it_reads_leaves_nothing_behind(
        caplog) -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        seen: list[Any] = []
        cycles = iter(range(100))

        async def instinct() -> None:
            if next(cycles) == 0:
                raise ValueError("before the listen")
            seen.append(await channels.receive(CHANNEL))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen
    with caplog.at_level(logging.WARNING, logger="nous.runtime"):
        assert asyncio.run(go()) == VALUES[1:]
    assert sum("did not read" in r.getMessage() for r in caplog.records) == 1


def test_tasks_of_one_instinct_take_the_message_once() -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        seen: list[Any] = []

        async def instinct() -> None:
            seen.extend(await asyncio.gather(channels.receive(CHANNEL),
                                             channels.receive(CHANNEL)))
        await _run(_runner(instinct), channels, lambda: not ch.pending)
        return seen
    assert sorted(asyncio.run(go())) == VALUES


def test_a_task_left_from_a_cycle_does_not_take_its_message_later() -> None:
    async def go() -> Any:
        channels = ChannelRegistry()
        await channels.send(CHANNEL, "woke")
        go_on = asyncio.Event()
        left: list[asyncio.Task] = []

        async def late() -> Any:
            await go_on.wait()
            return await channels.receive(CHANNEL, timeout=0.01)

        async def instinct() -> None:
            left.append(asyncio.create_task(late()))
        await _run(_runner(instinct), channels, lambda: bool(left))
        go_on.set()
        return await left[0]
    assert asyncio.run(go()) is None


def test_two_listeners_of_one_channel_share_the_messages() -> None:
    async def go() -> list[Any]:
        channels, ch = await _filled()
        seen: list[Any] = []

        def reader() -> Any:
            async def instinct() -> None:
                seen.append(await channels.receive(CHANNEL))
                await asyncio.sleep(0)
            return instinct
        await asyncio.gather(*(
            _run(_runner(reader(), name), channels, lambda: not ch.pending)
            for name in ("A", "B")))
        return seen
    assert sorted(asyncio.run(go())) == VALUES


def test_a_cycle_run_inside_another_leaves_the_outer_message() -> None:
    async def go() -> list[Any]:
        channels = ChannelRegistry()
        await channels.send(CHANNEL, "inner")
        seen: list[Any] = []

        async def inside() -> None:
            seen.append(await channels.receive(CHANNEL, timeout=0.01))
        inner = _runner(inside)

        async def outside() -> None:
            await inner._run_listener_cycle(channels)
            seen.append(await channels.receive("Up_Note", timeout=0.01))
        outer = _runner(outside, "Outer")
        outer._listen_channel = "Up_Note"
        await channels.send("Up_Note", "outer")
        await outer._run_listener_cycle(channels)
        return seen
    assert asyncio.run(go()) == ["inner", "outer"]
