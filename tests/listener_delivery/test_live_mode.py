import asyncio
import tempfile
import unittest
from pathlib import Path

from .integration import HotReloadEngine, compile_pair, pair
from .recovery import Trial, until


legacy = pair.replace(
    "let item = listen Sender::Parcel\n        remember seen = item.serial",
    "remember seen += 1",
)


class LiveModeTests(unittest.IsolatedAsyncioTestCase):
    async def refuse(self, rt, text):
        before = [(r, r._instinct, r._delivery, r._heal, r._heartbeat)
                  for r in rt._runners]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.nous"
            path.write_text(text)
            engine = HotReloadEngine(rt, path)
            await engine._reload()
        self.assertEqual(engine._reload_count, 0)
        self.assertIn("live delivery mode changed for Receiver", str(engine._errors))
        self.assertFalse(engine._retry_busy)
        for runner, instinct, delivery, heal, heartbeat in before:
            self.assertIs(runner._instinct, instinct)
            self.assertIs(runner._delivery, delivery)
            self.assertIs(runner._heal, heal)
            self.assertEqual(runner._heartbeat, heartbeat)

    async def test_legacy_listener_keeps_consuming(self):
        rt = compile_pair(legacy)[0].build_runtime()
        sender, receiver = rt._runners
        sender._heartbeat = 60
        receiver._heartbeat = .05
        owner = receiver._instinct.__self__
        main = asyncio.create_task(rt.run())
        try:
            await until(lambda: receiver._cycle_count == 1)
            await self.refuse(rt, pair)
            await sender._instinct()
            await until(lambda: receiver._cycle_count == 2)
            self.assertEqual(owner.seen, 2)
        finally:
            await rt.shutdown()
            await asyncio.wait_for(main, 3)

    async def test_faulted_listener_keeps_recovery_ticket(self):
        trial = Trial()
        ticket = await trial.start()
        self.addAsyncCleanup(trial.close)
        await self.refuse(trial.rt, legacy)
        self.assertIs(trial.status().ticket, ticket)
        self.assertEqual(trial.ch.pending, 1)
        self.assertTrue(trial.request(ticket))
        await until(lambda: trial.r._cycle_count == 1)
        self.assertEqual(trial.old.seen, 1)
        self.assertEqual(trial.ch.pending, 0)
