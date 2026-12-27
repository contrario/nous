import asyncio
import unittest
from .integration import compile_pair, pair, reload_case, clone_case


class ListenerIntegration(unittest.TestCase):
    def test_new_code_without_reload(self):
        async def run():
            module, _ = compile_pair(pair.replace("seen = item.serial", "seen = item.serial + 100"))
            runtime = module.build_runtime()
            sender, receiver = runtime._runners
            await sender._instinct()
            await asyncio.wait_for(receiver._run_listener_cycle(runtime.channels), 2)
            self.assertEqual(receiver._instinct.__self__.seen, 101)
            self.assertEqual(receiver._cycle_count, 1)
        asyncio.run(run())

    def test_only_current_receiver_handles_queued_message(self):
        row = asyncio.run(reload_case())
        self.assertEqual((row["completed"], row["old_seen"], row["current_seen"]), (1, 0, 101))

    def test_message_injected_after_swap(self):
        row = asyncio.run(reload_case(after_swap=True))
        self.assertEqual((row["completed"], row["old_seen"], row["current_seen"]), (1, 0, 101))

    def test_next_send_reaches_active_queue(self):
        row = asyncio.run(reload_case())
        self.assertEqual(row["next_send_active_pending"], 1)

    def test_reload_count(self):
        self.assertEqual(asyncio.run(reload_case())["reload_count"], 1)

    def test_clone_inherits_channel_and_delivery(self):
        row = asyncio.run(clone_case())
        self.assertEqual((row["clone_channel"], row["clone_delivery"]), ("Sender_Parcel", True))
