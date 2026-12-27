import asyncio
import tempfile
from functools import lru_cache
from pathlib import Path
from .integration import HotReloadEngine, compile_pair, pair
from dataclasses import replace



@lru_cache(None)
def fixture(double=False):
    text = pair.replace("remember seen = item.serial",
                        "remember seen += item.serial\n        let second = listen Sender::Parcel\n        remember seen += second.serial") if double else pair
    return compile_pair(text)[0]


async def until(check):
    async with asyncio.timeout(4):
        while not check():
            await asyncio.sleep(.001)


class Trial:
    def __init__(self, double=False):
        self.rt = fixture(double).build_runtime()
        self.s,self.r = self.rt._runners
        self.old = self.r._instinct.__self__
        self.request = self.rt.request_listener_recovery
        self.check = self.rt.cost_tracker.pre_check
        self.count = 0
        self.identities = set()

    async def fail(self,*args):
        self.count += 1
        self.identities.add(asyncio.current_task())
        raise TimeoutError("controlled admission timeout")

    async def allow(self,*args):
        self.count += 1
        self.identities.add(asyncio.current_task())
        return await self.check(*args)

    async def start(self):
        self.ch = await self.rt.channels.get(self.r._listen_channel)
        self.rt.cost_tracker.pre_check = self.fail
        self.s._heartbeat=60
        self.r._heartbeat=.05
        self.main=asyncio.create_task(self.rt.run())
        await until(lambda:self.status() and self.status().state=="faulted")
        self.sup=self.r._supervisor
        self.task=self.sup.owner
        assert self.ch.pending==1 and self.ch._total_received==0
        self.rt.cost_tracker.pre_check=self.allow
        assert self.rt.listener_status("Sender") is None
        assert self.rt.listener_status("missing") is None
        ticket=self.status().ticket
        assert ticket and not self.request(replace(ticket)) and not self.request(None)
        return ticket

    def status(self):
        return self.rt.listener_status(self.r.name)

    async def reload(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.nous"
            p.write_text(pair.replace("seen = item.serial","seen = item.serial + 100"))
            engine=HotReloadEngine(self.rt,p)
            await engine._reload()
            assert engine._reload_count==1 and not engine._errors

    async def close(self):
        await self.rt.shutdown()
        await asyncio.wait_for(self.main,4)
        assert self.task.done() and self.sup.state=="closed"
