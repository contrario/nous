import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def bot(monkeypatch):
    class Bot:
        def __init__(self):
            self.commands = {}

    monkeypatch.setitem(sys.modules, "noesis_engine", None)
    monkeypatch.setitem(sys.modules, "noesis_telegram", SimpleNamespace(NoesisTelegramBot=Bot))
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "noesis_superbrain.py"))
    return Bot()


@pytest.mark.parametrize("command", ["superbrain", "sb"])
def test_hybrid_reply(bot, command):
    def think(query):
        assert query == "hello"
        return dict(source="hybrid", noesis_score=0.8, superbrain_chunks=2,
                    superbrain_domains=["a", "b"], latency_ms=12.5, merged_response="answer")

    bot.engine = SimpleNamespace(superbrain_think=think)
    reply = bot.commands[command](1, " hello ")
    assert reply == "Hybrid: hello\nSource: hybrid\nScore: 0.8\nSB: 2 chunks a,b\n12.5ms\n\nanswer"


def test_empty_and_error(bot):
    assert bot.commands["sb"](1, " ") == "Usage: /superbrain <query>"
    bot.engine = SimpleNamespace(superbrain_think=lambda query: {"error": "offline"})
    assert bot.commands["sb"](1, "hello") == "Error: offline"
