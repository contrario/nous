import asyncio
import unittest
from pathlib import Path
from unittest.mock import AsyncMock
from parser import parse_nous
from validator import validate_program
from typechecker import typecheck_program
from codegen import generate_python, assert_no_undefined_names, NousCodeGen
from runtime import SoulRunner, SoulWakeStrategy

PAIR = Path(__file__).with_name("pair.nous").read_text()
READ = "let item = listen Sender::Parcel"
STORE = "remember seen = item.serial"
DOUBLE = PAIR.replace(STORE, STORE + "\n        let second = listen Sender::Parcel\n        remember seen = seen * 10 + second.serial")


def build(text):
    p = parse_nous(text)
    if not validate_program(p).ok or not typecheck_program(p).ok:
        raise ValueError("invalid fixture")
    src = generate_python(p)
    assert_no_undefined_names(src)
    ns = {"__name__": "delivery_fixture"}
    exec(compile(src, "delivery_fixture", "exec"), ns)
    return ns["build_runtime"]()


class Delivery(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        parse_nous(PAIR)

    async def prepare(self, text=PAIR, count=1):
        self.rt = build(text)
        self.sender, self.r = self.rt._runners
        self.mem = self.r._instinct.__self__
        self.ch = await self.rt.channels.get("Sender_Parcel")
        for _ in range(count):
            await self.sender._instinct()

    async def cycle(self):
        await asyncio.wait_for(self.r._run_listener_cycle(self.rt.channels), 2)

    def state(self):
        return self.ch._total_received, self.ch.pending, self.r._cycle_count, self.mem.seen

    async def test_double(self):
        await self.prepare(DOUBLE, 2)
        await self.cycle()
        self.assertEqual(self.state(), (2, 0, 1, 12))

    async def test_direct_double(self):
        await self.prepare(DOUBLE, 2)
        await asyncio.wait_for(self.r._instinct(), 2)
        self.assertEqual(self.state(), (2, 0, 0, 12))

    async def test_skip(self):
        text = PAIR.replace(READ + "\n        " + STORE, "if seen == 99 {\n            " + READ + "\n            " + STORE + "\n        }")
        await self.prepare(text)
        self.assertIsNone(self.r._delivery)
        await self.cycle()
        self.assertEqual(self.state(), (1, 0, 1, 0))

    async def test_memory_collision(self):
        await self.prepare(PAIR.replace("seen: int", "_deliver: int = 0\n        seen: int"))
        self.assertIsNone(self.r._delivery)
        self.assertEqual(self.mem._deliver, 0)

    async def test_wrong_channel_and_multiple_inputs(self):
        p = parse_nous(PAIR)
        generator = NousCodeGen(p)
        generator.generate()
        rec = p.souls[1]
        self.assertEqual(generator._delivery_binding(rec), "item")
        generator._incoming["Receiver"].append("Other")
        self.assertIsNone(generator._delivery_binding(rec))
        generator._incoming["Receiver"].pop()
        rec.instinct.statements[0].value["type"] = "Other"
        self.assertIsNone(generator._delivery_binding(rec))

    async def test_denial_retains_then_delivers(self):
        await self.prepare()
        self.r._heartbeat = .01
        self.rt.cost_tracker._spent = self.rt.cost_tracker._ceiling + 1
        await self.cycle()
        self.assertEqual(self.state(), (0, 1, 0, 0))
        self.rt.cost_tracker.reset()
        self.rt.cost_tracker.__dict__.pop("pre_check",None)
        await self.cycle()
        self.assertEqual(self.state(), (1, 0, 1, 1))

    async def test_cancel_precheck_retains_then_delivers(self):
        await self.prepare()
        entered = asyncio.Event()
        async def hold(*args):
            entered.set()
            await asyncio.Event().wait()
        self.rt.cost_tracker.pre_check = hold
        t = asyncio.create_task(self.r._run_listener_cycle(self.rt.channels))
        try:
            await asyncio.wait_for(entered.wait(), 2)
        finally:
            t.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await t
        self.assertEqual(self.state(), (0, 1, 0, 0))
        self.rt.cost_tracker.reset()
        self.rt.cost_tracker.__dict__.pop("pre_check",None)
        await self.cycle()
        self.assertEqual(self.state(), (1, 0, 1, 1))

    async def test_cancel_second_then_fresh_cycle(self):
        await self.prepare(DOUBLE)
        t = asyncio.create_task(self.r._run_listener_cycle(self.rt.channels))
        try:
            async with asyncio.timeout(2):
                while self.mem.seen != 1:
                    await asyncio.sleep(0)
        finally:
            t.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await t
        self.assertEqual(self.state(), (1, 0, 0, 1))
        await self.sender._instinct()
        await self.sender._instinct()
        await self.cycle()
        self.assertEqual(self.state(), (3, 0, 1, 23))

    async def test_legacy_runner(self):
        await self.prepare()
        fn = AsyncMock()
        legacy = SoulRunner("Old", SoulWakeStrategy.LISTENER, fn, AsyncMock(), "Sender_Parcel")
        await asyncio.wait_for(legacy._run_listener_cycle(self.rt.channels), 2)
        fn.assert_awaited_once_with()
        self.assertEqual(legacy._cycle_count, 1)

    async def test_no_retry_type_error(self):
        await self.prepare()
        self.r._delivery = AsyncMock(side_effect=TypeError("inside"))
        self.r._instinct = AsyncMock()
        with self.assertRaisesRegex(TypeError, "inside"):
            await self.cycle()
        self.r._instinct.assert_not_awaited()
        self.r._delivery.assert_awaited_once()
        self.assertEqual(self.r._delivery.await_args.args[0].serial, 1)
        self.assertEqual(self.state(), (1, 0, 0, 0))

    async def test_listen_only(self):
        await self.prepare(PAIR.replace(STORE, ""))
        await self.cycle()
        self.assertEqual(self.state(), (1, 0, 1, 0))
