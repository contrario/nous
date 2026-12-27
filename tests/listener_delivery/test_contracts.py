import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from .integration import HotReloadEngine, compile_pair, pair
from .recovery import Trial,until
from .schema import changed, compatible


def doubled():
    body=pair[pair.index("message Parcel"):pair.index("nervous_system")]
    extra=body.replace("Parcel","Receipt").replace("Sender","Origin").replace("Receiver","Sink").replace("serial","index")
    return pair.replace("nervous_system",extra+"nervous_system").replace("Sender -> Receiver","Sender -> Receiver\n    Origin -> Sink")


def bindings(rt):
    return [(r,r._instinct,r._delivery,r._heal,r._listen_channel,r._heartbeat,r._tier,r._model,r._alive)
            for r in rt._runners]


class Contracts(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.path=Path(td.name)/"test.nous"

    def world(self,text=pair):
        rt=compile_pair(text)[0].build_runtime()
        self.addAsyncCleanup(rt.sense_executor.close)
        return rt

    async def refuse(self,rt,text):
        compile_pair(text)
        before=bindings(rt)
        self.path.write_text(text)
        engine=HotReloadEngine(rt,self.path)
        await engine._reload()
        self.assertIn("message contracts",str(engine._errors))
        self.assertEqual(engine._reload_count,0)
        self.assertFalse(engine._retry_busy)
        self.assertEqual(engine._soul_versions,{})
        self.assertEqual(bindings(rt),before)
        for old,new in zip(before,bindings(rt),strict=True):
            for i in range(4):
                self.assertIs(old[i],new[i])

    async def test_type_change_and_fifo(self):
        rt=self.world()
        sender,r=rt._runners
        ch=await rt.channels.get(r._listen_channel)
        for _ in range(3):
            await sender._instinct()
        await self.refuse(rt,pair.replace("serial: int","serial: float").replace("seen: int","seen: float"))
        self.assertEqual((ch.pending,ch._total_received),(3,0))
        for expected in (1,2,3):
            await r._run_listener_cycle(rt.channels)
            self.assertEqual(r._instinct.__self__.seen,expected)

    async def test_default_and_field_order(self):
        text=pair.replace("serial: int","serial: int\n    note: int = 1")
        rt=self.world(text)
        await self.refuse(rt,text.replace("note: int = 1","note: int = 2"))
        await self.refuse(rt,text.replace("serial: int\n    note: int = 1","note: int = 1\n    serial: int"))

    async def test_empty_and_in_flight_send(self):
        rt=self.world()
        s,r=rt._runners
        ch=await rt.channels.get(r._listen_channel)
        await self.refuse(rt,changed)
        async with rt.channels._lock:
            task=asyncio.create_task(s._instinct())
            await until(lambda:s._instinct.__self__.counter==1)
            self.assertFalse(task.done())
            self.assertEqual(ch.pending,0)
            await self.refuse(rt,changed)
        await asyncio.wait_for(task,2)
        await r._run_listener_cycle(rt.channels)
        self.assertEqual(r._instinct.__self__.seen,1)

    async def test_one_incompatible_channel_prevents_partial_swap(self):
        text=doubled()
        rt=self.world(text)
        for name in ("Sender","Origin"):
            await rt._listener(name)._instinct()
        await self.refuse(rt,text.replace("index","number").replace("item.serial","item.serial + 100"))
        for name in ("Receiver","Sink"):
            r=rt._listener(name)
            ch=await rt.channels.get(r._listen_channel)
            self.assertEqual((ch.pending,ch._total_received),(1,0))
            await r._run_listener_cycle(rt.channels)
            self.assertEqual(r._instinct.__self__.seen,1)

    async def test_refusal_precedes_removal_and_addition(self):
        text=doubled()
        rt=self.world(text)
        await rt._listener("Sender")._instinct()
        replacement=text.replace("Sink","NewSink").replace("serial","number")
        await self.refuse(rt,replacement)
        self.assertIsNone(rt._listener("NewSink"))
        self.assertTrue(rt._listener("Sink")._alive)
        self.assertEqual((await rt.channels.get("Sender_Parcel")).pending,1)

    async def test_declaration_reordering_is_compatible(self):
        text=doubled()
        rt=self.world(text)
        parcel="message Parcel {\n    serial: int\n}\n"
        reordered=text.replace(parcel,"").replace("soul Origin {",parcel+"soul Origin {")
        self.assertNotEqual(text,reordered)
        self.assertLess(reordered.index("message Receipt"),reordered.index("message Parcel"))
        await rt._listener("Sender")._instinct()
        self.path.write_text(reordered)
        engine=HotReloadEngine(rt,self.path)
        await engine._reload()
        self.assertEqual(engine._reload_count,1)
        r=rt._listener("Receiver")
        await r._run_listener_cycle(rt.channels)
        self.assertEqual(r._instinct.__self__.seen,1)

    async def test_add_and_delete_declaration(self):
        extra=pair.replace("soul Sender", "message Spare { value: int }\nsoul Sender")
        await self.refuse(self.world(),extra)
        await self.refuse(self.world(extra),pair)

    async def test_missing_active_contract(self):
        rt=self.world()
        await rt._runners[0]._instinct()
        del rt._message_contracts
        await self.refuse(rt,compatible)
        self.assertEqual((await rt.channels.get("Sender_Parcel")).pending,1)

    async def test_missing_replacement_contract(self):
        rt=self.world()
        new=self.world(compatible)
        del new._message_contracts
        before=bindings(rt)
        module=SimpleNamespace(build_runtime=lambda:new)
        engine=HotReloadEngine(rt,self.path)
        self.assertFalse(await engine._swap_souls(module,compile_pair(compatible)[1]))
        self.assertIn("contracts unavailable",str(engine._errors))
        self.assertEqual(before,bindings(rt))
        for r in new._runners:
            self.assertIs(r._instinct.__self__._runtime,new)

    async def test_refusal_then_compatible_reload(self):
        x=Trial()
        ticket=await x.start()
        try:
            self.path.write_text(changed)
            engine=HotReloadEngine(x.rt,self.path)
            before=x.status()
            await engine._reload()
            self.assertEqual(x.status(),before)
            self.assertIs(x.status().ticket,ticket)
            self.path.write_text(compatible)
            await engine._reload()
            self.assertEqual(engine._reload_count,1)
            self.assertEqual(x.status().revision,1)
            self.assertFalse(x.request(ticket))
            self.assertTrue(x.request(x.status().ticket))
            await until(lambda:x.r._cycle_count==1)
            self.assertEqual(x.r._instinct.__self__.seen,101)
            self.assertEqual((x.old.seen,x.ch.pending,x.ch._total_received),(0,0,1))
        finally:
            await x.close()
