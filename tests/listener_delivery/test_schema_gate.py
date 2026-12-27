import asyncio
import tempfile
import unittest
from pathlib import Path
from .schema import changed, compatible, queued
from .recovery import Trial
from .integration import HotReloadEngine, compile_pair


class SchemaGate(unittest.IsolatedAsyncioTestCase):
    async def test_incompatible_reload_preserves_old_binding_and_queue(self):
        compile_pair(changed)
        x=Trial()
        ticket=await x.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"test.nous"
                p.write_text(changed)
                engine=HotReloadEngine(x.rt,p)
                await engine._reload()
                self.assertEqual(engine._reload_count,0,"incompatible queued message accepted")
                self.assertTrue(engine._errors)
            self.assertIs(x.r._instinct.__self__,x.old)
            self.assertIs(x.status().ticket,ticket)
            self.assertEqual((x.ch.pending,x.ch._total_received),(1,0))
            self.assertTrue(x.request(ticket))
            async with asyncio.timeout(2):
                while x.r._cycle_count!=1:
                    await asyncio.sleep(.001)
            self.assertEqual(x.old.seen,1)
        finally:
            await x.close()

    async def test_compatible_queued_reload(self):
        row=await queued(compatible)
        self.assertEqual((row["seen"],row["completed"],row["pending"]),(101,1,0))
