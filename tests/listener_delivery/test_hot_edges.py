import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from .integration import HotReloadEngine, compile_pair, pair

def revision(offset):
    return pair.replace("seen = item.serial", f"seen = item.serial + {offset}")

async def until(check):
    async with asyncio.timeout(4):
        while not check():
            await asyncio.sleep(.002)

class ReloadEdges(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, cls.program = compile_pair(pair)

    async def asyncSetUp(self):
        self.rt = self.module.build_runtime()
        self.s, self.r = self.rt._runners
        self.old = self.r._instinct.__self__
        self.ch = await self.rt.channels.get(self.r._listen_channel)
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.path = Path(td.name)/"program.nous"
        self.path.write_text(revision(100))
        self.engine = HotReloadEngine(self.rt, self.path, poll_interval=.02)

    def bindings(self):
        return [(r.name, r._instinct, r._heal, r._delivery, r._listen_channel) for r in self.rt._runners]

    def current(self):
        soul = self.r._instinct.__self__
        self.assertIs(soul, self.r._delivery.__self__)
        self.assertIs(soul, self.r._heal.__self__)
        self.assertIs(self.rt, soul._runtime)
        self.assertIs(self.rt, self.s._instinct.__self__._runtime)
        return soul

    async def cycle(self):
        await asyncio.wait_for(self.r._run_listener_cycle(self.rt.channels), 2)

    async def test_waiting_runner_follows_two_reloads(self):
        task = asyncio.create_task(self.r.run(self.rt.channels))
        try:
            for i in (1, 2):
                await until(lambda: any(not g.done() for g in self.ch._queue.ready._waiters))
                self.path.write_text(revision(100*i))
                await self.engine._reload()
                self.assertEqual(self.engine._reload_count, i)
                owner = self.current()
                self.assertIsNot(owner, self.old)
                await self.s._instinct()
                await until(lambda: self.r._cycle_count == i)
                self.assertEqual(owner.seen, 100*i+1)
                self.assertEqual(self.old.seen, 0)
                self.assertEqual(self.ch.pending, 0)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_channel_change_refused_before_removal(self):
        before = self.bindings()
        await self.s._instinct()
        self.path.write_text(revision(100).replace("Sender", "Replacement"))
        await self.engine._reload()
        self.assertEqual(self.bindings(), before)
        self.assertIn("wake route changed", str(self.engine._errors))
        self.assertFalse(self.engine._retry_busy)
        self.assertEqual(self.engine._reload_count, 0)
        await self.cycle()
        self.assertEqual(self.old.seen, 1)

    async def test_inconsistent_owner_rejected(self):
        before = self.bindings()
        replacement = self.module.build_runtime()
        replacement._runners[1]._delivery = self.r._delivery
        builder = SimpleNamespace(build_runtime=lambda: replacement)
        self.assertFalse(await self.engine._swap_souls(builder, self.program))
        self.assertEqual(before, self.bindings())
        self.assertIn("inconsistent callback", str(self.engine._errors))

    async def test_no_builder_refused(self):
        before = self.bindings()
        self.assertFalse(await self.engine._swap_souls(SimpleNamespace(), self.program))
        self.assertEqual(self.bindings(), before)

    async def test_unset_and_restore_delivery(self):
        self.path.write_text(pair.replace("let item = listen Sender::Parcel\n        remember seen = item.serial","remember seen += 1"))
        await self.engine._reload()
        self.assertIsNone(self.r._delivery)
        await self.s._instinct()
        await self.cycle()
        self.assertEqual(self.r._instinct.__self__.seen, 1)
        self.path.write_text(revision(200))
        await self.engine._reload()
        await self.s._instinct()
        await self.cycle()
        self.assertEqual(self.current().seen, 201)
        self.assertEqual(self.engine._reload_count, 2)

    async def test_watcher_retries_after_admission(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def hold(*args):
            entered.set()
            await release.wait()
            return True
        self.rt.cost_tracker.pre_check = hold
        await self.s._instinct()
        cycle = asyncio.create_task(self.cycle())
        watcher = asyncio.create_task(self.engine.run())
        try:
            await asyncio.wait_for(entered.wait(), 2)
            await until(lambda: self.engine._last_mtime > 0)
            os.utime(self.path, (self.engine._last_mtime+2,)*2)
            await until(lambda: self.engine._retry_busy)
            self.assertIs(self.current(), self.old)
            self.assertEqual(self.engine._reload_count, 0)
            release.set()
            await cycle
            await until(lambda: self.engine._reload_count == 1)
            self.assertEqual(self.old.seen, 1)
            self.assertFalse(self.engine._retry_busy)
            await self.s._instinct()
            await self.cycle()
            self.assertEqual(self.current().seen, 101)
        finally:
            release.set()
            watcher.cancel()
            cycle.cancel()
            await asyncio.gather(watcher, cycle, return_exceptions=True)

    async def test_cancel_second_read_releases_guard(self):
        text = pair.replace("remember seen = item.serial","remember seen = item.serial\n        let next_item = listen Sender::Parcel\n        remember seen = next_item.serial")
        self.path.write_text(text)
        await self.engine._reload()
        await self.s._instinct()
        t = asyncio.create_task(self.r._run_listener_cycle(self.rt.channels))
        try:
            await until(lambda: self.current().seen == 1)
            self.path.write_text(revision(100))
            await self.engine._reload()
            self.assertTrue(self.engine._retry_busy)
        finally:
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)
        self.assertEqual(self.r._active_deliveries, 0)
        await self.engine._reload()
        self.assertEqual(self.engine._reload_count, 2)
        await self.s._instinct()
        await self.cycle()
        self.assertEqual(self.current().seen, 101)
