import asyncio
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as Obj

import pytest

from codegen import generate_python
from parser import parse_nous_file
from runtime import ChannelRegistry

ROOT = Path(__file__).resolve().parents[1]


def example(name, monkeypatch):
    mod = ModuleType("isolated_" + name)
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    source = generate_python(parse_nous_file(ROOT / (name + ".nous")))
    exec(compile(source, name, "exec"), vars(mod))
    return mod


class Host:
    def __init__(self, **answers):
        self.channels = ChannelRegistry()
        self.sense_executor = self
        self.answers = answers
        self.calls = []

    async def call(self, tool, args):
        self.calls.append((tool, args))
        return self.answers[tool]

    async def run(self, soul):
        await asyncio.wait_for(soul.instinct(), 2)


@pytest.mark.parametrize("scores,expected,completed", [
    ([], [], 1),
    ([0.9, 0.8], [0.9, 0.8], 1),
    ([0.6, 0.9], [], 0),
    ([0.9, 0.6, 0.8], [0.9], 0),
])
def test_searcher_counts_forwarded_results(monkeypatch, scores, expected, completed):
    mod = example("research_pipeline", monkeypatch)

    async def run():
        host = Host(ddgs_search=[Obj(title="A", snippet="B", relevance=v, url="offline") for v in scores])
        soul = mod.Soul_Searcher(host)
        await host.channels.send("Coordinator_Query", mod.Query(topic="test", depth=1, requester="Q"))
        await host.run(soul)
        channel = await host.channels.get("Searcher_Finding")
        assert [channel.receive_nowait().relevance for _ in expected] == expected
        with pytest.raises(asyncio.QueueEmpty):
            channel.receive_nowait()
        assert soul.sources_found == len(expected)
        assert soul.queries_processed == completed

    asyncio.run(run())


@pytest.mark.parametrize("confidence,expected", [(0.8, []), (0.81, ["send_chat", "send_telegram"])])
def test_customer_escalation(monkeypatch, confidence, expected):
    mod = example("customer_service", monkeypatch)

    async def run():
        host = Host(classify_intent=Obj(priority="normal"), check_sentiment=Obj(score=-0.6),
                    search_kb=Obj(answer="done", category="case", confidence=confidence),
                    send_chat=None, send_email=None, send_telegram=None)
        await host.channels.send("Intake_Ticket", mod.Ticket(customer_id="A", text="B", channel="C", priority="normal"))
        await host.run(mod.Soul_Triage(host))
        ticket = (await host.channels.get("Triage_Ticket")).receive_nowait()
        assert ticket.priority == "urgent"
        await host.channels.send("Triage_Ticket", ticket)
        await host.run(mod.Soul_Specialist(host))
        assert (await host.channels.get("Specialist_Resolution"))._queue.qsize() == 1
        await host.run(mod.Soul_Responder(host))
        assert [k for k, _ in host.calls if k.startswith("send_")] == expected

    asyncio.run(run())


def test_monitor_counts_one_check(monkeypatch):
    mod = example("infra_monitor", monkeypatch)

    async def run():
        host = Host(check_positions=Obj(ok=True))
        soul = mod.Soul_Watcher(host)
        await host.run(soul)
        assert host.calls == [("check_positions", {})]
        assert soul.check_count == 1

    asyncio.run(run())


@pytest.mark.parametrize("ok", [True, False])
def test_mcp_delivery(monkeypatch, ok):
    mod = example("mcp_example", monkeypatch)

    async def run():
        host = Host(mcp_discover=None, mcp_call=Obj(ok=ok, text="offline"))
        finder = mod.Soul_Finder(host)
        await host.run(finder)
        assert finder.docs_found == int(ok)
        if ok:
            await host.run(mod.Soul_Summarizer(host))
            publisher = mod.Soul_Publisher(host)
            await host.run(publisher)
            assert publisher.posted == 1
            assert host.calls[-1][1]["text"] == "offline"
        assert [args["tool"] for k, args in host.calls if k == "mcp_call"] == (
            ["search_files", "send_message"] if ok else ["search_files"])

    asyncio.run(run())


@pytest.mark.parametrize("found", [True, False])
def test_router_counts_exactly_one_outcome(monkeypatch, found):
    mod = example("stdlib/router/main", monkeypatch)

    async def run():
        host = Host(resolve_route=Obj(found=found, target="dst"),
                    deliver_message=Obj(ok=True, elapsed=0.1))
        await host.channels.send("Router_Routable", Obj(topic="a", payload="data"))
        soul = mod.Soul_Router(host)
        await host.run(soul)
        assert (soul.routed_count, soul.dropped_count) == (int(found), int(not found))
        assert len(host.calls) == 1 + int(found)

    asyncio.run(run())


@pytest.mark.parametrize("status", ["success", "failed"])
def test_scheduler_counts_exactly_one_outcome(monkeypatch, status):
    mod = example("stdlib/scheduler/main", monkeypatch)

    async def run():
        host = Host(cron_check=[Obj(task_id="task", payload="data")],
                    execute_task=Obj(status=status, output="ok", elapsed=0.1))
        soul = mod.Soul_Scheduler(host)
        await host.run(soul)
        assert soul.completed + soul.failed == 1
        assert soul.completed == int(status == "success")

    asyncio.run(run())
