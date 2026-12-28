"""
NOUS Hot Reload Engine — Ζεστή Επαναφόρτωση (Zesti Epanafortosi)
=================================================================
Watches .nous source file for changes during runtime.
On change: reparse → recompile → diff souls → swap runners.
Zero downtime. No process restart.
"""
from __future__ import annotations

import asyncio
import importlib
import importlib.util
import logging
import py_compile
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("nous.hot_reload")


def _policies_in_force(runtime: Any) -> Any:
    """The policies a runtime asks and whether it records; None without any."""
    ctx = getattr(runtime, "replay_ctx", None)
    engine = getattr(ctx, "_intervention_engine", None)
    if engine is None:
        return None
    return getattr(ctx, "mode", None), engine.declaration()


class HotReloadEngine:

    def __init__(
        self,
        runtime: Any,
        source_path: Path,
        poll_interval: float = 2.0,
    ) -> None:
        self._runtime = runtime
        self._source_path = source_path
        self._poll_interval = poll_interval
        self._alive = True
        self._last_mtime: float = 0.0
        self._reload_count = 0
        self._retry_busy = False
        self._last_reload_time: float = 0.0
        self._errors: list[str] = []
        self._soul_versions: dict[str, int] = {}

    async def run(self) -> None:
        self._last_mtime = self._get_mtime()
        log.info(
            f"Hot reload engine started (source={self._source_path.name}, "
            f"interval={self._poll_interval}s)"
        )
        while self._alive:
            try:
                await asyncio.sleep(self._poll_interval)
                current_mtime = self._get_mtime()
                if current_mtime > self._last_mtime or self._retry_busy:
                    self._last_mtime = current_mtime
                    log.info(f"═══ HOT RELOAD: change detected in {self._source_path.name} ═══")
                    await self._reload()
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Hot reload engine error: {e}")

        log.info(f"Hot reload engine stopped: {self._reload_count} reloads")

    def _get_mtime(self) -> float:
        try:
            return self._source_path.stat().st_mtime
        except OSError:
            return 0.0

    async def _reload(self) -> None:
        t0 = time.perf_counter()
        self._errors.clear()
        self._retry_busy = False

        new_program = self._parse()
        if new_program is None:
            return

        if not self._validate(new_program):
            return

        gen_path = self._compile(new_program)
        if gen_path is None:
            return

        module = self._load_module(gen_path)
        if module is None:
            return

        if not await self._swap_souls(module, new_program):  # __s366_swap_refused_return_v1__
            return

        elapsed = (time.perf_counter() - t0) * 1000
        self._reload_count += 1
        self._last_reload_time = time.time()

        log.info(
            f"  Reload #{self._reload_count} complete ({elapsed:.0f}ms)\n"
            f"  ═══ HOT RELOAD COMPLETE ═══"
        )

    def _parse(self) -> Any:
        try:
            script_dir = str(self._source_path.parent)
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)

            nous_dir = str(Path(__file__).parent)
            if nous_dir not in sys.path:
                sys.path.insert(0, nous_dir)

            import parser as parser_mod
            if hasattr(parser_mod, '_PARSER_CACHE'):
                parser_mod._PARSER_CACHE.clear()

            from parser import parse_nous
            source = self._source_path.read_text(encoding="utf-8")
            program = parse_nous(source)
            soul_count = len(program.souls)
            log.info(f"  Parse OK: {soul_count} souls")
            return program
        except Exception as e:
            self._errors.append(f"Parse error: {e}")
            log.error(f"  Parse FAILED: {e}")
            return None

    def _validate(self, program: Any) -> bool:
        try:
            from validator import NousValidator
            v = NousValidator(program)
            result = v.validate()
            if not result.ok:
                for e in result.errors:
                    self._errors.append(f"Validate: {e}")
                    log.error(f"  Validate ERROR: {e}")
                return False
            for w in result.warnings:
                log.warning(f"  Validate WARN: {w}")
            log.info("  Validate OK")
            return True
        except Exception as e:
            self._errors.append(f"Validate error: {e}")
            log.error(f"  Validate FAILED: {e}")
            return False

    def _compile(self, program: Any) -> Optional[Path]:
        try:
            from codegen import NousCodeGen, assert_no_undefined_names
            cg = NousCodeGen(program)
            code = cg.generate()
            assert_no_undefined_names(code, str(self._source_path), required=True)

            tmp = tempfile.NamedTemporaryFile(
                suffix=".py", mode="w", delete=False,
                dir=str(self._source_path.parent),
                prefix="_hot_reload_",
            )
            tmp.write(code)
            tmp.close()
            tmp_path = Path(tmp.name)

            try:
                py_compile.compile(str(tmp_path), doraise=True)
            except py_compile.PyCompileError as e:
                self._errors.append(f"py_compile: {e}")
                log.error(f"  Compile FAILED: {e}")
                tmp_path.unlink(missing_ok=True)
                return None

            log.info(f"  Compile OK: {code.count(chr(10)) + 1} lines")
            return tmp_path
        except Exception as e:
            self._errors.append(f"Compile error: {e}")
            log.error(f"  Compile FAILED: {e}")
            return None

    def _load_module(self, gen_path: Path) -> Any:
        try:
            mod_name = f"_hot_reload_{self._reload_count}"
            spec = importlib.util.spec_from_file_location(mod_name, str(gen_path))
            if spec is None or spec.loader is None:
                log.error("  Module load FAILED: invalid spec")
                return None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            log.info(f"  Module loaded: {mod_name}")
            return module
        except Exception as e:
            self._errors.append(f"Module load: {e}")
            log.error(f"  Module load FAILED: {e}")
            return None
        finally:
            gen_path.unlink(missing_ok=True)

    async def _swap_souls(self, module: Any, program: Any) -> bool:
        def refuse(reason: str) -> bool:
            self._errors.append(f"Swap refused: {reason}")
            log.error(f"  Swap refused: {reason}; world unchanged")
            return False

        if not callable(getattr(module, "build_runtime", None)):
            return refuse("missing build_runtime")

        from runtime import UnpriceableSoulModel  # __s366_swap_build_first_v1__
        try:
            new_rt = module.build_runtime()
        except UnpriceableSoulModel as exc:
            return refuse(str(exc))

        active = getattr(getattr(self._runtime, "replay_ctx", None), "store", None)
        staged = getattr(getattr(new_rt, "replay_ctx", None), "store", None)
        if staged is not None and staged is not active:
            staged.close()

        old = {r.name: r for r in self._runtime._runners}
        new = {r.name: r for r in new_rt._runners}
        if len(old) != len(self._runtime._runners) or len(new) != len(new_rt._runners):
            return refuse("duplicate runner name")
        if new.keys() != {s.name for s in program.souls}:
            return refuse("runner set differs from program")
        added = new.keys() - old.keys()
        removed = old.keys() - new.keys()
        common = old.keys() & new.keys()

        current_engine = self._runtime._mitosis_engine
        next_engine = new_rt._mitosis_engine
        if current_engine and any(current_engine._clones.values()):
            return refuse("retire active clones before reloading")
        if (set(current_engine._configs) if current_engine else set()) != (
                set(next_engine._configs) if next_engine else set()):
            return refuse("mitosis registrations changed")
        for name in common:
            previous, replacement = old[name], new[name]
            if (previous.wake_strategy != replacement.wake_strategy
                    or previous._listen_channel != replacement._listen_channel):
                return refuse(f"wake route changed for {name}")
            if (self._runtime._runner_group is not None
                    and (previous._delivery is None) != (replacement._delivery is None)):
                return refuse(f"live delivery mode changed for {name}, restart required")
        owners = []
        for name, runner in new.items():
            owner = getattr(runner._instinct, "__self__", None)
            if owner is None or getattr(owner, "_runtime", None) is not new_rt:
                return refuse(f"invalid instance for {name}")
            for callback in (runner._heal, runner._delivery):
                if callback is not None and getattr(callback, "__self__", None) is not owner:
                    return refuse(f"inconsistent callback for {name}")
            owners.append(owner)
        if any(r._active_deliveries for r in old.values()):
            self._retry_busy = True
            return refuse("listener cycle in progress")

        active_contracts = getattr(self._runtime, "_message_contracts", None)
        next_contracts = getattr(new_rt, "_message_contracts", None)
        if not isinstance(active_contracts, tuple) or not isinstance(next_contracts, tuple):
            return refuse("message contracts unavailable, restart required")
        if active_contracts != next_contracts:
            return refuse("message contracts changed, restart required")
        # The engine that asks the policies stays with the running runtime.
        # __s522_hot_reload_policies_v1__
        if _policies_in_force(self._runtime) != _policies_in_force(new_rt):
            return refuse("policies changed, restart required")

        for owner in owners:
            owner._runtime = self._runtime
        for name in removed:
            self._runtime.remove_soul(name)
            log.info(f"  Soul REMOVED: {name}")
        for name in common:
            old_runner, new_runner = old[name], new[name]
            old_runner._instinct = new_runner._instinct
            old_runner._delivery = new_runner._delivery
            old_runner._heal = new_runner._heal
            old_runner._tier = new_runner._tier
            old_runner._model = new_runner._model  # __s366_swap_model_v1__
            old_runner._heartbeat = new_runner._heartbeat
            if old_runner._supervisor is not None:
                old_runner._supervisor.rebound()
            version = self._soul_versions.get(name, 0) + 1
            self._soul_versions[name] = version
            log.info(f"  Soul SWAPPED: {name} (v{version})")
        for name in added:
            new_runner = new[name]
            self._runtime.add_soul(new_runner)
            self._runtime._start_runner(new_runner)
            self._soul_versions[name] = 1
            log.info(f"  Soul ADDED: {name} (v1)")

        if current_engine and next_engine:
            current_engine._configs.update(next_engine._configs)
            current_engine._clone_factories.update(next_engine._clone_factories)
            current_engine._soul_listen_channels.update(next_engine._soul_listen_channels)

        log.info(
            f"  Swap summary: {len(added)} added, {len(common)} swapped, "
            f"{len(removed)} removed"
        )

        return True

    def stop(self) -> None:
        self._alive = False

    def status(self) -> dict[str, Any]:
        return {
            "source": str(self._source_path),
            "reload_count": self._reload_count,
            "last_reload": self._last_reload_time,
            "poll_interval": self._poll_interval,
            "soul_versions": dict(self._soul_versions),
            "errors": list(self._errors),
        }

    def print_status(self) -> str:
        lines: list[str] = []
        lines.append("")
        lines.append("  ═══ NOUS Hot Reload Status ═══")
        lines.append("")
        lines.append(f"  Source:           {self._source_path.name}")
        lines.append(f"  Poll interval:    {self._poll_interval}s")
        lines.append(f"  Total reloads:    {self._reload_count}")
        if self._last_reload_time:
            ago = time.time() - self._last_reload_time
            lines.append(f"  Last reload:      {ago:.0f}s ago")
        lines.append("")
        if self._soul_versions:
            lines.append("  Soul versions:")
            for name, ver in sorted(self._soul_versions.items()):
                lines.append(f"    {name}: v{ver}")
        if self._errors:
            lines.append("")
            lines.append("  Last errors:")
            for e in self._errors[-3:]:
                lines.append(f"    ✗ {e}")
        lines.append("")
        lines.append("  ══════════════════════════════════════")
        return "\n".join(lines)
