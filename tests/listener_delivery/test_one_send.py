import asyncio
import unittest
from pathlib import Path

from parser import parse_nous_file
from validator import validate_program
from typechecker import typecheck_program
from codegen import generate_python, assert_no_undefined_names


def waiting_on(task):
    frame = task.get_coro()
    names = []
    while hasattr(frame, "cr_code"):
        names.append(frame.cr_code.co_qualname)
        frame = frame.cr_await
    return names


class OneSend(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        program = parse_nous_file(Path(__file__).with_name("pair.nous"))
        if not validate_program(program).ok or not typecheck_program(program).ok:
            raise ValueError("Invalid fixture")
        source = generate_python(program)
        assert_no_undefined_names(source)
        module = {"__name__": "pair_fixture"}
        exec(compile(source, "pair_fixture", "exec"), module)
        cls.build = staticmethod(module["build_runtime"])

    async def asyncSetUp(self):
        self.rt = self.build()
        sender, self.receiver = self.rt._runners
        self.memory = self.receiver._instinct.__self__
        self.channel = await self.rt.channels.get("Sender_Parcel")
        self.assertEqual(self.receiver._listen_channel, "Sender_Parcel")
        self.assertEqual(self.state(), (0, 0, 0, 0, 0))
        await sender._instinct()
        self.assertEqual(self.state(), (1, 0, 1, 0, 0))

    def state(self):
        ch = self.channel
        return (ch._total_sent, ch._total_received, ch.pending,
                self.receiver._cycle_count, self.memory.seen)

    async def test_direct_control(self):
        await asyncio.wait_for(self.receiver._instinct(), timeout=2)
        self.assertEqual(self.state(), (1, 1, 0, 0, 1))

    async def test_one_send_one_listener_cycle(self):
        cycle = asyncio.create_task(self.receiver._run_listener_cycle(self.rt.channels))
        try:
            done, _ = await asyncio.wait({cycle}, timeout=2)
            if not done:
                chain = waiting_on(cycle)
                if self.state() == (1, 1, 0, 0, 0) and chain[-2:] == ["Channel.receive", "Queue.get"]:
                    self.fail(f"Blocked after dequeue: {self.state()} expected (1, 1, 0, 1, 1). Await chain: {chain}")
                raise TimeoutError(f"Inconclusive: {self.state()} {chain}")
            await cycle
            self.assertEqual(self.state(), (1, 1, 0, 1, 1))
        finally:
            if not cycle.done():
                cycle.cancel()
                await asyncio.gather(cycle, return_exceptions=True)
