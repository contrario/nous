import asyncio
import unittest
from pathlib import Path
from unittest.mock import AsyncMock
from .integration import HotReloadEngine, compile_pair
from .fixture import text
from runtime import Channel


async def wait(check):
    async with asyncio.timeout(3):
        while not check():
            await asyncio.sleep(.002)


class Clones(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, cls.program = compile_pair(text)

    async def asyncSetUp(self):
        self.rt = self.module.build_runtime()
        self.me = self.rt._mitosis_engine
        self.sender, self.parent = self.rt._runners
        self.ch = await self.rt.channels.get("Sender_Parcel")
        self.name = "Receiver"
        self.cfg = self.me._configs[self.name]

    async def asyncTearDown(self):
        self.me.stop()
        tasks = list(self.me._clone_tasks.values())
        for t in tasks:
            if not t.done():
                t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await self.rt.sense_executor.close()

    async def send(self, count):
        for _ in range(count):
            await self.sender._instinct()

    async def spawn(self):
        await self.send(6)
        await self.me._check_all()
        record, = self.me._clones[self.name]
        return record, self.me._find_runner(record.clone_name)

    async def test_real_threshold_and_gate(self):
        self.assertEqual(self.me._soul_listen_channels[self.name], self.parent._listen_channel)
        self.me.update_metrics(self.name,queue_depth=1000)
        await self.send(5)
        await self.me._check_all()
        self.assertEqual(self.me._total_clones,0)
        self.me.update_metrics(self.name,queue_depth=0)
        await self.send(1)
        await self.me._check_all()
        rec, = self.me._clones[self.name]
        c = self.me._find_runner(rec.clone_name)
        await wait(lambda:c._cycle_count==6)
        self.assertTrue(rec.verified)
        self.assertEqual(self.me._total_verified,1)
        self.assertEqual(c._model,self.parent._model)
        self.assertIs(c._delivery.__self__,c._instinct.__self__)
        self.assertIsNot(c._delivery.__self__,self.parent._instinct.__self__)
        self.assertEqual((self.parent._instinct.__self__.seen,c._instinct.__self__.seen),(0,6))

    async def test_gate_refusal_leaves_queue(self):
        self.me._verify_clone = AsyncMock(return_value=(False,"denied"))
        await self.send(6)
        await self.me._check_all()
        self.me._verify_clone.assert_awaited_once()
        self.assertEqual((self.me._total_rejected,self.me._total_clones,self.ch.pending),(1,0,6))
        self.assertFalse(self.me._clone_tasks)

    async def test_channel_mismatch_refused(self):
        self.me._soul_listen_channels[self.name]="Wrong"
        await self.send(6)
        await self.me._check_all()
        self.assertEqual((self.me._total_rejected,self.me._total_clones,self.ch.pending),(1,0,6))

    async def test_factory_returning_parent_refused(self):
        self.me._clone_factories[self.name]=lambda *_: self.parent._instinct.__self__
        await self.send(6)
        await self.me._check_all()
        self.assertEqual((self.me._total_rejected,self.me._total_clones,self.ch.pending),(1,0,6))

    async def test_idle_retirement_and_late_message(self):
        rec,c=await self.spawn()
        await wait(lambda:c._cycle_count==6 and bool(self.ch._queue.ready._waiters))
        handle=self.me._clone_tasks[c.name]
        self.assertTrue(await self.me._retire_clone(self.name,rec))
        self.assertTrue(handle.done())
        self.assertFalse(await self.me._retire_clone(self.name,rec))
        await self.send(1)
        self.assertEqual((self.ch.pending,c._cycle_count,self.me._total_retired),(1,6,1))
        await asyncio.wait_for(self.parent._run_listener_cycle(self.rt.channels),2)
        self.assertEqual(self.parent._instinct.__self__.seen,7)

    async def test_busy_retirement_deferred(self):
        release=asyncio.Event()
        real=self.rt.cost_tracker.pre_check
        async def hold(*args):
            await release.wait()
            return await real(*args)
        self.rt.cost_tracker.pre_check=hold
        rec,c=await self.spawn()
        await wait(lambda:c._active_deliveries==1)
        self.assertFalse(await self.me._retire_clone(self.name,rec))
        self.assertEqual(self.me._total_retired,0)
        release.set()
        await wait(lambda:c._cycle_count==6)
        self.assertTrue(await self.me._retire_clone(self.name,rec))

    async def test_retirement_trigger_sees_live_depth(self):
        src=text.replace("verify: true","verify: true\n        retire_trigger: queue_depth < 1\n        retire_cooldown: 1s\n        min_clones: 0")
        mod,_=compile_pair(src)
        rt=mod.build_runtime()
        me=rt._mitosis_engine
        try:
            for _ in range(6):
                await rt._runners[0]._instinct()
            await me._check_all()
            self.assertEqual((me._total_clones,me._total_retired),(1,0))
            c=rt._runners[-1]
            await wait(lambda:c._cycle_count==6)
            await me._check_all()
            self.assertEqual(me._total_retired,1)
        finally:
            me.stop()
            await asyncio.gather(*me._clone_tasks.values(),return_exceptions=True)
            await rt.sense_executor.close()

    async def test_reload_before_spawn_refreshes_factory(self):
        module,p=compile_pair(text.replace("seen = item.serial","seen = item.serial + 100"))
        hr=HotReloadEngine(self.rt,Path(__file__).with_name("pair.nous"))
        self.assertTrue(await hr._swap_souls(module,p))
        rec,c=await self.spawn()
        await wait(lambda:c._cycle_count==6)
        self.assertIs(c._instinct.__self__._runtime,self.rt)
        self.assertEqual(c._instinct.__self__.seen,106)
        self.assertEqual(self.parent._instinct.__self__.seen,0)

    async def test_reload_with_clone_refused_before_mutation(self):
        rec,c=await self.spawn()
        await wait(lambda:c._cycle_count==6)
        hr=HotReloadEngine(self.rt,Path(__file__).with_name("pair.nous"))
        before=[(r.name,r._instinct,r._delivery) for r in self.rt._runners]
        self.assertFalse(await hr._swap_souls(self.module,self.program))
        self.assertEqual(before,[(r.name,r._instinct,r._delivery) for r in self.rt._runners])
        self.assertIn("retire active clones",str(hr._errors))
        self.assertTrue(await self.me._retire_clone(self.name,rec))
        self.assertTrue(await hr._swap_souls(self.module,self.program))

    async def test_stop_cancels_waiting_clone(self):
        rec,c=await self.spawn()
        await wait(lambda:c._cycle_count==6 and bool(self.ch._queue.ready._waiters))
        t=self.me._clone_tasks[c.name]
        self.me.stop()
        await asyncio.gather(t,return_exceptions=True)
        await self.send(1)
        self.assertEqual((t.done(),self.ch.pending,c._cycle_count),(True,1,6))

    async def test_channel_timeout_and_cancel(self):
        ch=Channel("test")
        self.assertIsNone(await ch.receive(.005))
        await ch.send(1)
        self.assertIsNone(await ch.receive(0))
        self.assertEqual(await ch.receive(.5),1)
        t=asyncio.create_task(ch.receive(5))
        await wait(lambda:bool(ch._queue._getters))
        ch._queue.put_nowait(2)
        t.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await t
        self.assertEqual(await ch.receive(.5),2)
        self.assertEqual(ch._total_received,2)
