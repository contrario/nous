"""
NOUS Multi-World Runner — Πολύκοσμος (Polykosmos)
===================================================
Runs multiple .nous programs concurrently.
Each world gets its own runtime, channels, and task group.
Cross-world communication via shared channel bus.
"""
from __future__ import annotations

import asyncio
import logging
import sys
import time
from pathlib import Path
from types import ModuleType
from typing import Any
from uuid import uuid4

log = logging.getLogger("nous.multiworld")


class WorldInstance:
    def __init__(self, source_path: Path, compiled_code: str, world_name: str) -> None:
        self.source_path = source_path
        self.compiled_code = compiled_code
        self.world_name = world_name
        self.module: Any = None
        self.runtime: Any = None

    def load_module(self) -> Any:
        name = f"nous_world_{uuid4().hex}"
        module = ModuleType(name)
        module.__file__ = str(self.source_path)
        self.module = module
        self.runtime = None
        sys.modules[name] = module
        try:
            exec(compile(self.compiled_code, str(self.source_path), "exec",
                         dont_inherit=True), module.__dict__)
            if hasattr(module, "build_runtime"):
                self.runtime = module.build_runtime()
                if self.runtime.world_name != self.world_name:
                    raise ValueError(f"World name mismatch: {self.world_name}")
            elif not callable(getattr(module, "run_world", None)):
                raise ValueError(f"No runtime entry point for {self.world_name}")
        except BaseException:
            self.cleanup()
            raise
        return module

    def cleanup(self) -> None:
        if self.module is not None and sys.modules.get(self.module.__name__) is self.module:
            del sys.modules[self.module.__name__]


class SharedChannelBus:
    def __init__(self) -> None:
        self._channels: dict[str, asyncio.Queue[Any]] = {}

    async def connect(self, worlds: list[WorldInstance]) -> None:
        inputs = {}
        outputs = {}
        for world in worlds:
            rt = world.runtime
            if rt is None:
                continue
            for runner in rt._runners:
                runner._raise_unhandled = True
                channel = runner._listen_channel
                if channel and channel.startswith("@"):
                    key = (world.world_name, channel)
                    if key in inputs or runner._delivery is None:
                        raise ValueError(f"Ambiguous or unsupported cross-world route: {key}")
                    inputs[key] = world
            for route in getattr(rt, "_cross_outputs", ()):
                destination, sender, kind = route
                key = (destination, f"@{world.world_name}::{sender}::{kind}")
                outputs[key] = (world, route)
        if inputs.keys() != outputs.keys():
            raise ValueError(f"Unpaired cross-world routes: {sorted(inputs.keys() ^ outputs.keys())}")
        bindings = []
        for key, target in inputs.items():
            source, route = outputs[key]
            kind = route[2]
            left = dict(source.runtime._message_contracts).get(kind)
            right = dict(target.runtime._message_contracts).get(kind)
            if left is None or left != right:
                raise ValueError(f"Message contract mismatch: {key}")
            channel = await target.runtime.channels.get(key[1])
            binding = (channel, getattr(source.module, kind), getattr(target.module, kind))
            bindings.append((source.runtime.channels, route, binding))
        for registry, route, binding in bindings:
            registry._cross_routes[route] = binding

    def get_queue(self, channel: str) -> asyncio.Queue[Any]:
        if channel not in self._channels:
            self._channels[channel] = asyncio.Queue(maxsize=100)
        return self._channels[channel]

    async def publish(self, channel: str, message: Any, source_world: str = "") -> None:
        log.info("[BUS] %s → %s: %s", source_world, channel, type(message).__name__)
        await self.get_queue(channel).put({"source": source_world, "data": message})

    async def subscribe(self, channel: str, timeout: float = 30.0) -> Any:
        try:
            msg = await asyncio.wait_for(self.get_queue(channel).get(), timeout=timeout)
            return msg.get("data") if isinstance(msg, dict) else msg
        except asyncio.TimeoutError:
            return None


class MultiWorldRunner:
    def __init__(self) -> None:
        self.worlds: list[WorldInstance] = []
        self.bus = SharedChannelBus()
        self._senses: dict[tuple[str, str], Any] = {}
        self._running = False

    def add_world(self, source_path: Path, compiled_code: str, world_name: str) -> None:
        if self._running:
            raise RuntimeError("Cannot add a world during execution")
        if any(w.world_name == world_name for w in self.worlds):
            raise ValueError(f"Duplicate world: {world_name}")
        self.worlds.append(WorldInstance(source_path, compiled_code, world_name))

    def register_sense(self, world: str, name: str, handler: Any) -> None:
        if self._running or not any(w.world_name == world for w in self.worlds):
            raise ValueError(f"Expected a registered, inactive world: {world}")
        self._senses[world, name] = handler

    async def shutdown(self) -> None:
        for world in self.worlds:
            if world.runtime is not None:
                await world.runtime.shutdown()

    async def run_all(self) -> dict[str, str]:
        if self._running:
            raise RuntimeError("Multi-world runner already active")
        self._running = True
        results = {}
        try:
            for world in self.worlds:
                world.load_module()
                world.module.cross_bus = self.bus
                for (owner, name), handler in self._senses.items():
                    if owner == world.world_name:
                        world.runtime.register_sense(name, handler)
            await self.bus.connect(self.worlds)
            async with asyncio.TaskGroup() as group:
                for world in self.worlds:
                    group.create_task(self._run_world(world, results))
            return results
        finally:
            try:
                await self.shutdown()
            finally:
                for world in self.worlds:
                    if world.runtime is not None:
                        for route in getattr(world.runtime, "_cross_outputs", ()):
                            world.runtime.channels._cross_routes.pop(route, None)
                    world.cleanup()
                self._running = False

    async def _run_world(self, world: WorldInstance, results: dict[str, str]) -> None:
        start = time.monotonic()
        if world.runtime is None:
            await world.module.run_world()
        else:
            await world.runtime.run(install_signal_handlers=False)
        results[world.world_name] = f"OK ({time.monotonic() - start:.1f}s)"


async def run_multi(
    sources: list[Path],
    compile_fn: Any,
    parse_fn: Any,
    validate_fn: Any,
    *,
    senses: dict[tuple[str, str], Any] | None = None,
) -> int:
    runner = MultiWorldRunner()

    for source in sources:
        if not source.exists():
            log.error("File not found: %s", source)
            continue

        try:
            program = parse_fn(source)
            world_name = program.world.name if program.world else source.stem
            result = validate_fn(program)
            if not result.ok:
                for e in result.errors:
                    log.error("[%s] %s", world_name, e)
                continue
            code = compile_fn(program)
            runner.add_world(source, code, world_name)
            log.info("Compiled: %s → %s", source.name, world_name)
        except Exception as e:
            log.error("Compile error for %s: %s", source.name, e)

    if not runner.worlds or len(runner.worlds) != len(sources):
        log.error("Cannot start an incomplete world set")
        return 1

    try:
        for (world, name), handler in (senses or {}).items():
            runner.register_sense(world, name, handler)
        results = await runner.run_all()
    except Exception as exc:
        log.error("Multi-world execution failed: %s", exc)
        return 1
    log.info("")
    log.info("=" * 60)
    log.info("Multi-World Summary:")
    for name, status in results.items():
        log.info("  %s: %s", name, status)
    log.info("=" * 60)
    return 0
