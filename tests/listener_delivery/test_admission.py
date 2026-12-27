import asyncio
import unittest
from unittest.mock import AsyncMock
from .integration import compile_pair, pair
from runtime import Channel, SoulRunner
from .test_delivery import DOUBLE


async def until(check):
    async with asyncio.timeout(2):
        while not check():
            await asyncio.sleep(.001)


class Admission(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, _ = compile_pair(pair)
        cls.double, _ = compile_pair(DOUBLE)

    async def asyncSetUp(self):
        self.rt = self.module.build_runtime()
        self.s,self.r = self.rt._runners
        self.ch = Channel(self.r._listen_channel,2)
        self.rt.channels._channels[self.r._listen_channel] = self.ch
        self.tracker = self.rt.cost_tracker
        self.owner = self.r._instinct.__self__
        self.tasks = []
        self.original = self.tracker.pre_check

    def start(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

    async def asyncTearDown(self):
        for task in self.tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        await self.rt.sense_executor.close()

    async def cycle(self):
        await asyncio.wait_for(self.r._run_listener_cycle(self.rt.channels),2)

    def untouched(self,count=1):
        self.assertEqual((self.ch._total_sent,self.ch._total_received,self.ch.pending,
                          self.r._cycle_count,self.r._active_deliveries,self.owner.seen),
                         (count,0,count,0,0,0))

    async def test_real_cost_lock_cancel_capacity_fifo(self):
        await self.s._instinct()
        await self.s._instinct()
        async with self.tracker._lock:
            t=self.start(self.r._run_listener_cycle(self.rt.channels))
            await until(lambda:self.r._active_deliveries==1)
            third=self.start(self.s._instinct())
            await until(lambda:third.done() or bool(self.ch._queue._putters))
            self.assertFalse(third.done())
            t.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await t
            self.untouched(2)
        for expected in [1,2,3]:
            await self.cycle()
            self.assertEqual(self.owner.seen,expected)
            if expected==1:
                await asyncio.wait_for(third,1)
        self.assertEqual(self.ch.pending,0)

    async def test_timeout_does_not_call_heal(self):
        await self.s._instinct()
        await self.s._instinct()
        self.tracker.pre_check=AsyncMock(side_effect=TimeoutError("timeout"))
        heal=AsyncMock(wraps=self.r._heal)
        self.r._heal=heal
        with self.assertLogs(level="ERROR"):
            await asyncio.wait_for(self.r.run(self.rt.channels),2)
        self.untouched(2)
        heal.assert_not_awaited()
        self.assertEqual(self.r._admission_error,"TimeoutError")
        self.assertFalse(self.r._alive)

    async def test_check_fault_leaves_parcel_for_peer(self):
        await self.s._instinct()
        self.tracker.pre_check=AsyncMock(side_effect=RuntimeError("test"))
        await self.cycle()
        self.untouched()
        self.assertEqual(self.r._admission_error,"RuntimeError")
        self.tracker.pre_check=self.original
        other=self.peer()
        await other._run_listener_cycle(self.rt.channels)
        self.assertEqual(other._instinct.__self__.seen,1)

    async def test_shutdown_during_admission(self):
        await self.s._instinct()
        async with self.tracker._lock:
            t=self.start(self.r._run_listener_cycle(self.rt.channels))
            await until(lambda:self.r._active_deliveries==1)
            await self.rt.shutdown()
        await asyncio.wait_for(t,1)
        self.untouched()

    async def test_self_cancel_at_approval(self):
        async def cancel(*args):
            asyncio.current_task().cancel()
            return True
        self.tracker.pre_check=cancel
        await self.s._instinct()
        t=self.start(self.r._run_listener_cycle(self.rt.channels))
        with self.assertRaises(asyncio.CancelledError):
            await t
        self.untouched()

    async def test_backoff_releases_guard_and_wakes_on_shutdown(self):
        await self.s._instinct()
        self.r._heartbeat=30
        self.tracker._spent=self.tracker._ceiling+1
        self.tracker.pre_check=AsyncMock(wraps=self.original)
        self.r._sleep_or_shutdown=AsyncMock(wraps=self.r._sleep_or_shutdown)
        t=self.start(self.r.run(self.rt.channels))
        await until(lambda:self.r._sleep_or_shutdown.await_count>0)
        for _ in range(100):
            await asyncio.sleep(0)
        self.untouched()
        self.assertEqual(self.tracker.pre_check.await_count,1)
        self.r._sleep_or_shutdown.assert_awaited_once_with(30)
        await self.rt.shutdown()
        await asyncio.wait_for(t,1)
        self.untouched()

    async def test_idle_timeout_and_wait_cancel(self):
        self.tracker.pre_check=AsyncMock(wraps=self.original)
        self.r._heartbeat=.01
        await self.cycle()
        self.r._heartbeat=1
        t=self.start(self.r._run_listener_cycle(self.rt.channels))
        await until(lambda:bool(self.ch._queue.ready._waiters))
        t.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await t
        self.tracker.pre_check.assert_not_awaited()
        await self.s._instinct()
        await self.cycle()
        self.assertEqual(self.owner.seen,1)
        self.assertFalse(self.ch._queue.ready.is_set())

    def peer(self):
        obj=type(self.owner)(self.rt)
        runner=SoulRunner("Peer",self.r.wake_strategy,obj.instinct,obj.heal,self.r._listen_channel,
                          model=self.r._model,delivery_fn=obj._deliver)
        self.rt.add_soul(runner)
        return runner

    async def race(self,direct,deny):
        other=self.peer()
        self.r._heartbeat=.01
        entered,go=asyncio.Event(),asyncio.Event()
        async def gate(name,*args):
            if name==self.r.name:
                entered.set()
                await go.wait()
                if deny:
                    return False
            return await self.original(name,*args)
        self.tracker.pre_check=gate
        await self.s._instinct()
        t=self.start(self.r._run_listener_cycle(self.rt.channels))
        await asyncio.wait_for(entered.wait(),1)
        if direct:
            await other._instinct()
        else:
            await other._run_listener_cycle(self.rt.channels)
        go.set()
        await asyncio.wait_for(t,1)
        self.assertEqual((other._instinct.__self__.seen,self.r._cycle_count,self.owner.seen),(1,0,0))
        self.assertFalse(self.ch._queue.ready.is_set())
        self.tracker.pre_check=self.original
        await self.s._instinct()
        await self.cycle()
        self.assertEqual((self.owner.seen,self.ch._total_received,self.ch.pending),(2,2,0))

    async def test_competing_listener(self):
        await self.race(False,False)

    async def test_competing_direct_read(self):
        await self.race(True,False)

    async def test_denial_with_allowed_peer(self):
        await self.race(False,True)

    async def test_late_cancel_not_requeued(self):
        rt=self.double.build_runtime()
        try:
            s,r=rt._runners
            ch=await rt.channels.get(r._listen_channel)
            await s._instinct()
            t=self.start(r._run_listener_cycle(rt.channels))
            await until(lambda:r._instinct.__self__.seen==1)
            t.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await t
            self.assertEqual((r._interrupted_deliveries,r._cycle_count,ch.pending,ch._total_received),(1,0,0,1))
            self.assertEqual(r._instinct.__self__.seen,1)
        finally:
            await rt.sense_executor.close()

    async def test_real_runner_retry_after_budget_reset(self):
        await self.s._instinct()
        self.r._heartbeat=.05
        self.tracker._spent=self.tracker._ceiling+1
        self.r._sleep_or_shutdown=AsyncMock(wraps=self.r._sleep_or_shutdown)
        t=self.start(self.r.run(self.rt.channels))
        await until(lambda:self.r._sleep_or_shutdown.await_count>0)
        self.untouched()
        self.tracker.reset()
        await until(lambda:self.r._cycle_count==1)
        await self.rt.shutdown()
        await asyncio.wait_for(t,1)
        self.assertEqual((self.owner.seen,self.ch._total_sent,self.ch._total_received,self.ch.pending),(1,1,1,0))

    async def test_idle_message_while_stopping(self):
        self.tracker.pre_check=AsyncMock(wraps=self.original)
        t=self.start(self.r._run_listener_cycle(self.rt.channels))
        await until(lambda:bool(self.ch._queue.ready._waiters))
        self.r.stop()
        await self.s._instinct()
        await asyncio.wait_for(t,1)
        self.tracker.pre_check.assert_not_awaited()
        self.untouched()

    async def test_two_messages_two_approvals(self):
        other=self.peer()
        await self.s._instinct()
        await self.s._instinct()
        entered,go=asyncio.Event(),asyncio.Event()
        async def hold(name,*args):
            if name==self.r.name:
                entered.set()
                await go.wait()
            return await self.original(name,*args)
        self.tracker.pre_check=hold
        t=self.start(self.r._run_listener_cycle(self.rt.channels))
        await asyncio.wait_for(entered.wait(),1)
        await other._run_listener_cycle(self.rt.channels)
        self.assertTrue(self.ch._queue.ready.is_set())
        self.assertEqual(self.ch.pending,1)
        go.set()
        await asyncio.wait_for(t,1)
        self.assertEqual((other._instinct.__self__.seen,self.owner.seen),(1,2))
        self.assertEqual((other._cycle_count,self.r._cycle_count,self.ch._total_received),(1,1,2))
        self.assertFalse(self.ch._queue.ready.is_set())
