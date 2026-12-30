"""A hot reload that changes the policies is refused, not half applied (S522).

The swap replaces souls; the engine that asks the policies belongs to the
running runtime and stays. Before this, a changed policy was dropped with
no error.  # __s522_hot_reload_policies_tests_v1__
"""
from __future__ import annotations

import asyncio
import types
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("pyflakes")

from codegen import generate_python
from hot_reload_engine import HotReloadEngine
from intervention import InterventionBlocked
from parser import parse_nous

SOURCE = """world W {
    law CostCeiling = $0.10 per cycle
    heartbeat = %(heartbeat)s
%(replay)s%(policies)s}
soul A {
    mind: deepseek-r1 @ Tier1
    senses: [http_get]
    memory { n: int = 0 }
    instinct { let r = sense http_get(url: "http://x") }
    heal { on timeout => retry(2, exponential) }
}
"""


def _policy(name: str = "P", signal: str = 'sense == "http_get"',
            action: str = "block", extra: str = "") -> str:
    return (f'    policy {name} {{\n        kind: "sense.invoke"\n'
            f"        signal: {signal}\n        weight: 1.0\n"
            f"        action: {action}\n{extra}    }}\n")


def _source(tmp_path: Path, policies: str = "", record: bool = True,
            heartbeat: str = "5m") -> str:
    replay = "" if not record else (
        "    replay {\n        enabled: true\n        mode: record\n"
        f'        store: jsonl\n        path: "{tmp_path / "r.jsonl"}"\n    }}\n')
    return SOURCE % {"replay": replay, "policies": policies,
                     "heartbeat": heartbeat}


def _start(request, tmp_path: Path, source: str) -> tuple[Any, HotReloadEngine, Path]:
    f = tmp_path / "p.nous"
    f.write_text(source, encoding="utf-8")
    ns: dict[str, Any] = {"__name__": "generated"}
    exec(compile(generate_python(parse_nous(source)), "generated", "exec"), ns)
    rt = ns["build_runtime"]()
    if rt.replay_ctx.store is not None:
        request.addfinalizer(rt.replay_ctx.store.close)
    return rt, HotReloadEngine(rt, f, poll_interval=0.05), f


def _reload(engine: HotReloadEngine, f: Path, source: str) -> str:
    f.write_text(source, encoding="utf-8")
    asyncio.run(engine._reload())
    return " ".join(engine._errors)


def _blocked(rt: Any) -> bool:
    ran: list[str] = []

    async def call(tool: str, kwargs: Any) -> str:
        ran.append(tool)
        return "ok"

    rt.sense_executor = types.SimpleNamespace(call=call)
    soul = rt._runners[0]._instinct.__self__
    try:
        asyncio.run(soul._sense("http_get", url="http://x"))
    except InterventionBlocked:
        assert ran == []
        return True
    return False


OTHER = 'sense == "other"'


@pytest.mark.parametrize("before,after", [
    (_policy(), _policy(signal=OTHER)),
    (_policy(signal=OTHER), _policy()),
    ("", _policy()),
    (_policy(), ""),
    (_policy(), _policy(action="log_only")),
    (_policy(), _policy() + _policy(name="Q", signal=OTHER)),
    (_policy(action="inject_message", extra='        message: "a"\n'),
     _policy(action="inject_message", extra='        message: "b"\n')),
], ids=["signal", "signal_to_block", "added", "removed", "action", "second",
        "message"])
def test_a_changed_policy_refuses_the_reload(request, tmp_path, before, after) -> None:
    rt, engine, f = _start(request, tmp_path, _source(tmp_path, before))
    was, instinct = _blocked(rt), rt._runners[0]._instinct
    said = _reload(engine, f, _source(tmp_path, after))
    assert "policies changed, restart required" in said
    assert engine._reload_count == 0
    assert rt._runners[0]._instinct is instinct
    assert _blocked(rt) is was


@pytest.mark.parametrize("before,after", [(False, True), (True, False)])
def test_recording_turned_on_or_off_beside_a_policy_refuses(
        request, tmp_path, before, after) -> None:
    rt, engine, f = _start(request, tmp_path, _source(tmp_path, _policy(), before))
    said = _reload(engine, f, _source(tmp_path, _policy(), after))
    assert "policies changed, restart required" in said
    assert engine._reload_count == 0 and _blocked(rt)  # recorded or not (S525)


@pytest.mark.parametrize("policies", ["", _policy()],
                         ids=["none", "blocking"])
def test_the_same_policies_reload_and_stay_in_force(request, tmp_path, policies) -> None:
    rt, engine, f = _start(request, tmp_path, _source(tmp_path, policies))
    instinct = rt._runners[0]._instinct
    assert _reload(engine, f, _source(tmp_path, policies, heartbeat="7m")) == ""
    assert engine._reload_count == 1
    assert rt._runners[0]._instinct is not instinct
    assert rt._runners[0]._heartbeat == 420
    assert _blocked(rt) is bool(policies)


def test_recording_turned_on_without_a_policy_is_no_policy_change(
        request, tmp_path) -> None:
    rt, engine, f = _start(request, tmp_path, _source(tmp_path, "", False))
    assert _reload(engine, f, _source(tmp_path, "", True)) == ""
    assert engine._reload_count == 1


def test_a_refused_reload_is_mended_by_the_old_policies(request, tmp_path) -> None:
    rt, engine, f = _start(request, tmp_path, _source(tmp_path, _policy()))
    assert _reload(engine, f, _source(tmp_path, "")) != ""
    assert _reload(engine, f, _source(tmp_path, _policy())) == ""
    assert engine._reload_count == 1 and _blocked(rt)
