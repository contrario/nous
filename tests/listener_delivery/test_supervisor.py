import asyncio
import unittest

from .recovery import Trial, until


class ListenerSupervisor(unittest.IsolatedAsyncioTestCase):
    async def start(self, double=False):
        self.trial = Trial(double)
        self.ticket = await self.trial.start()
        self.addAsyncCleanup(self.trial.close)
        return self.trial

    async def test_one_owner_accepts_one_request(self):
        trial = await self.start()
        gate = asyncio.Event()

        async def submit():
            await gate.wait()
            return trial.request(self.ticket)

        requests = [asyncio.create_task(submit()) for _ in range(32)]
        gate.set()
        self.assertEqual(sum(await asyncio.gather(*requests)), 1)
        await until(lambda: trial.status().completed == 1)
        status = trial.status()
        self.assertEqual((status.accepted, status.claims, status.starts), (1, 1, 2))
        self.assertEqual(trial.identities, {trial.task})
        self.assertEqual((trial.old.seen, trial.ch.pending), (1, 0))

    async def test_second_fault_requires_new_ticket(self):
        trial = await self.start()
        trial.rt.cost_tracker.pre_check = trial.fail
        self.assertTrue(trial.request(self.ticket))
        await until(lambda: trial.status().episode == 2)
        self.assertFalse(trial.request(self.ticket))
        self.assertEqual((trial.ch.pending, trial.status().claims), (1, 0))
        trial.rt.cost_tracker.pre_check = trial.allow
        self.assertTrue(trial.request(trial.status().ticket))
        await until(lambda: trial.status().completed == 1)
        self.assertEqual((trial.count, trial.ch._total_received), (3, 1))

    async def test_removed_listener_cannot_consume_next_parcel(self):
        trial = await self.start(double=True)
        self.assertTrue(trial.request(self.ticket))
        await until(lambda: trial.old.seen == 1)
        self.assertTrue(trial.rt.remove_soul("Receiver"))
        await trial.s._instinct()
        await until(trial.task.done)
        self.assertEqual(trial.old.seen, 1)
        self.assertEqual(trial.ch.pending, 1)
        self.assertEqual(trial.ch.receive_nowait().serial, 2)
        self.assertEqual(trial.r._interrupted_deliveries, 1)
        self.assertEqual(trial.r._cycle_count, 0)

    async def test_shutdown_interrupts_second_listen(self):
        trial = await self.start(double=True)
        self.assertTrue(trial.request(self.ticket))
        await until(lambda: trial.old.seen == 1)
        await trial.rt.shutdown()
        await until(trial.main.done)
        status = trial.status()
        self.assertEqual((status.claims, status.interruptions, status.completed), (1, 1, 0))
        self.assertEqual(status.state, "closed")
        self.assertIsNone(status.ticket)

    async def test_shutdown_cancels_admission_before_claim(self):
        trial = await self.start()
        entered = asyncio.Event()
        cancelled = asyncio.Event()

        async def hold(*args):
            entered.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise

        trial.rt.cost_tracker.pre_check = hold
        self.assertTrue(trial.request(self.ticket))
        await asyncio.wait_for(entered.wait(), 2)
        await trial.rt.shutdown()
        await until(trial.main.done)
        self.assertTrue(cancelled.is_set())
        self.assertEqual(trial.rt.pending_admissions(), ())
        self.assertEqual((trial.ch.pending, trial.status().claims), (1, 0))

    async def test_removed_owner_visible_until_late_approval_returns(self):
        trial = await self.start()
        entered = asyncio.Event()
        cancelled = asyncio.Event()
        release = asyncio.Event()
        self.addCleanup(release.set)

        async def hold(*args):
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                cancelled.set()
                await release.wait()
            return True

        trial.rt.cost_tracker.pre_check = hold
        self.assertTrue(trial.request(self.ticket))
        await asyncio.wait_for(entered.wait(), 2)
        self.assertTrue(trial.rt.remove_soul("Receiver"))
        await asyncio.wait_for(cancelled.wait(), 2)
        pending, = trial.rt.pending_admissions()
        self.assertEqual(pending.name, "Receiver")
        self.assertFalse(pending.registered)
        self.assertIsNone(trial.status())
        self.assertFalse(trial.request(self.ticket))
        release.set()
        await until(trial.task.done)
        self.assertEqual(trial.rt.pending_admissions(), ())
        self.assertEqual((trial.ch.pending, trial.ch._total_received, trial.old.seen), (1, 0, 0))
