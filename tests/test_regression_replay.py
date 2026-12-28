import asyncio
import hashlib
from unittest.mock import AsyncMock, call

import pytest

import regression_harness as harness
from codegen import NousCodeGen
from parser import parse_nous_file
from replay_store import EventStore

SOURCES = ["test_replay.nous", "tests/test_replay_e2e.nous"]


@pytest.mark.parametrize("name", SOURCES)
def test_replay_digest_and_drift(tmp_path, monkeypatch, name):
    source = harness.ROOT / name
    code = NousCodeGen(parse_nous_file(source)).generate()
    target = tmp_path / "example.nous"
    text = source.read_text(encoding="utf-8")
    target.write_text(text, encoding="utf-8")
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "BASELINE_PATH", tmp_path / "manifest.json")
    assert harness.collect_state()[target.name] == {
        "hash": hashlib.sha256(code.encode()).hexdigest(),
        "error": None, "replay_block": True, "skipped": False,
    }
    assert harness.cmd_baseline() == 0
    assert harness.cmd_verify() == 0
    target.write_text(text.replace("seed_base: 42", "seed_base: 43"), encoding="utf-8")
    assert harness.cmd_verify() == 1


@pytest.mark.parametrize("keyword", ["replay", "αναπαραγωγή"])
def test_invalid_replay_refused(tmp_path, monkeypatch, keyword):
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "BASELINE_PATH", tmp_path / "manifest.json")
    (tmp_path / "bad.nous").write_text(f"world T {{\n{keyword} {{", encoding="utf-8")
    assert harness.cmd_baseline() == 1
    assert not harness.BASELINE_PATH.exists()


@pytest.mark.parametrize("keyword", ["replay", "αναπαραγωγή"])
def test_inline_replay_metadata(tmp_path, monkeypatch, keyword):
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    path = tmp_path / "inline.nous"
    path.write_text(f"world T {{ {keyword} {{ enabled: false }} }}", encoding="utf-8")
    row = harness.collect_state()[path.name]
    assert row["hash"] and row["replay_block"]


@pytest.mark.parametrize("name", SOURCES)
def test_generated_record_and_replay(name, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    log = tmp_path / "events.jsonl"
    program = parse_nous_file(harness.ROOT / name)
    config = program.world.replay
    config.path = str(log)
    soul = program.souls[0]
    tool = soul.senses[0]

    async def run(mode):
        config.mode = mode
        namespace = {"__name__": "generated_replay"}
        exec(compile(NousCodeGen(program).generate(), name, "exec"), namespace)
        runtime = namespace["build_runtime"]()
        assert runtime.replay_ctx.mode == mode
        with runtime.replay_ctx.store as store:
            invoke = AsyncMock(side_effect=[101, 102, 103])
            runtime.sense_executor.call = invoke
            agent = namespace["Soul_" + soul.name](runtime)
            observed = agent._sense
            values = []

            async def capture(*args, **kwargs):
                value = await observed(*args, **kwargs)
                values.append(value)
                return value

            agent._sense = capture
            for _ in range(3):
                await agent.instinct()
            assert values == [101, 102, 103]
            if mode == "record":
                assert invoke.await_args_list == [call(tool, {})] * 3
            else:
                invoke.assert_not_called()
                assert store.next_event() is None

    asyncio.run(run("record"))
    with EventStore.open(log, mode="replay") as store:
        assert store.verify()[0]
    original = log.read_bytes()
    asyncio.run(run("replay"))
    assert log.read_bytes() == original


def test_replay_metadata_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "BASELINE_PATH", tmp_path / "manifest.json")
    path = tmp_path / "demo.nous"
    path.write_text("world T { heartbeat = 1s }", encoding="utf-8")
    assert harness.cmd_baseline() == 0
    path.write_text("world T { heartbeat = 1s replay { enabled: false } }", encoding="utf-8")
    assert harness.cmd_verify() == 1
