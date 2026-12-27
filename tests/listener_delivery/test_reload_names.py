import asyncio
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codegen import undefined_name_gate_available
from .integration import HotReloadEngine, compile_pair, pair
from .recovery import Trial, until


valid = pair.replace("seen = item.serial", "seen = item.serial + 100")
invalid = pair.replace("seen = item.serial", "seen = world.config.threshold")
requires_checker = unittest.skipUnless(undefined_name_gate_available(), "requires Pyflakes")


class ReloadNames(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(sys.path.__setitem__, slice(None), sys.path[:])
        self.path = Path(directory.name) / "demo.nous"
        self.rt = compile_pair(pair)[0].build_runtime()
        self.engine = HotReloadEngine(self.rt, self.path)

    async def refuse(self, source, reason):
        engine = self.engine
        before = [(r, r._instinct, r._delivery, r._heal) for r in engine._runtime._runners]
        versions = dict(engine._soul_versions)
        stamp = engine._last_reload_time
        count = engine._reload_count
        self.path.write_text(source)
        with patch.object(engine, "_load_module", wraps=engine._load_module) as load:
            await engine._reload()
        load.assert_not_called()
        self.assertIn(reason, str(engine._errors))
        self.assertEqual(engine._reload_count, count)
        self.assertEqual(engine._last_reload_time, stamp)
        self.assertEqual(engine._soul_versions, versions)
        self.assertFalse(engine._retry_busy)
        self.assertEqual(list(self.path.parent.glob("_hot_reload_*")), [])
        for runner, instinct, delivery, heal in before:
            self.assertIs(runner._instinct, instinct)
            self.assertIs(runner._delivery, delivery)
            self.assertIs(runner._heal, heal)

    async def deliver(self, expected):
        sender, receiver = self.rt._runners
        await sender._instinct()
        await asyncio.wait_for(receiver._run_listener_cycle(self.rt.channels), 2)
        self.assertEqual(receiver._instinct.__self__.seen, expected)

    @requires_checker
    async def test_invalid_then_compatible(self):
        await self.refuse(invalid, "world_config")
        await self.deliver(1)
        self.path.write_text(valid)
        await self.engine._reload()
        self.assertEqual(self.engine._errors, [])
        self.assertEqual(self.engine._reload_count, 1)
        await self.deliver(101)

    @requires_checker
    async def test_unbound_name_preserves_last_good_reload(self):
        self.path.write_text(valid)
        await self.engine._reload()
        self.assertEqual(self.engine._reload_count, 1)
        await self.refuse(pair.replace("seen = item.serial", "seen = MISSING"), "MISSING")
        await self.deliver(101)

    @requires_checker
    async def test_live_fault_retains_ticket_and_pending_parcel(self):
        trial = Trial()
        ticket = await trial.start()
        self.addAsyncCleanup(trial.close)
        self.engine = HotReloadEngine(trial.rt, self.path)
        await self.refuse(invalid, "world_config")
        self.assertIs(trial.status().ticket, ticket)
        self.assertEqual((trial.ch.pending, trial.ch._total_received), (1, 0))
        self.assertTrue(trial.request(ticket))
        await until(lambda: trial.r._cycle_count == 1)
        self.assertEqual(trial.old.seen, 1)
        self.assertEqual((trial.ch.pending, trial.ch._total_received), (0, 1))

    async def test_missing_checker_keeps_current_binding(self):
        with patch.dict(sys.modules, {"pyflakes": None, "pyflakes.api": None}):
            await self.refuse(valid, "Pyflakes")
        await self.deliver(1)

    @requires_checker
    async def test_checker_exception_keeps_current_binding(self):
        with patch("pyflakes.api.check", side_effect=RuntimeError("analysis failed")):
            await self.refuse(valid, "analysis failed")
        await self.deliver(1)

    @requires_checker
    async def test_reporter_failure_keeps_current_binding(self):
        def fail(code, filename, reporter):
            reporter.unexpectedError(filename, "source unavailable")
            return 1

        with patch("pyflakes.api.check", side_effect=fail):
            await self.refuse(valid, "source unavailable")
        await self.deliver(1)

    @requires_checker
    async def test_generated_syntax_error_keeps_current_binding(self):
        with patch("codegen.NousCodeGen.generate", return_value="def broken("):
            await self.refuse(valid, "syntax error")
        await self.deliver(1)
