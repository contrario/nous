import asyncio
import tempfile
from pathlib import Path
from types import ModuleType
from parser import parse_nous
from validator import validate_program
from typechecker import typecheck_program
from codegen import generate_python, assert_no_undefined_names
from hot_reload_engine import HotReloadEngine

path = Path(__file__).with_name("pair.nous")
pair = path.read_text()

def compile_pair(text):
    p = parse_nous(text)
    assert validate_program(p).ok and typecheck_program(p).ok
    src = generate_python(p)
    assert_no_undefined_names(src)
    module = ModuleType("test_pair")
    exec(compile(src, "test_pair", "exec"), vars(module))
    return module, p

async def reload_case(after_swap=False):
    initial, _ = compile_pair(pair)
    rt = initial.build_runtime()
    sender, runner = rt._runners
    old = runner._instinct.__self__
    if not after_swap:
        await sender._instinct()
    with tempfile.TemporaryDirectory() as td:
        source = Path(td)/"hot.nous"
        source.write_text(pair.replace("seen = item.serial", "seen = item.serial + 100"))
        engine = HotReloadEngine(rt, source)
        await engine._reload()
        assert not engine._errors, engine._errors
    current = runner._instinct.__self__
    assert current is not old
    if after_swap:
        parcel = sender._instinct.__func__.__globals__["Parcel"](serial=1)
        await rt.channels.send("Sender_Parcel", parcel)
    handoff = getattr(runner, "_delivery", None)
    ch = await rt.channels.get("Sender_Parcel")
    cycle = asyncio.create_task(runner._run_listener_cycle(rt.channels))
    try:
        done, _ = await asyncio.wait([cycle], timeout=1)
        if done:
            await cycle
    finally:
        if not cycle.done():
            cycle.cancel()
            await asyncio.gather(cycle, return_exceptions=True)
    state = dict(reload_count=engine._reload_count, completed=runner._cycle_count, removed=ch._total_received,
                 old_seen=old.seen, current_seen=current.seen, expected_current=101,
                 delivery_owner="none" if handoff is None else "old" if handoff.__self__ is old else "current" if handoff.__self__ is current else "other",
                 current_uses_active_runtime=current._runtime is rt)
    await sender._instinct()
    state["next_send_active_pending"] = ch.pending
    state["next_send_replacement_pending"] = (await current._runtime.channels.get("Sender_Parcel")).pending
    return state

async def clone_case():
    text = pair.replace("    instinct {\n        let item", """    mitosis {
        trigger: queue_depth > 5
        max_clones: 2
        cooldown: 120s
        verify: true
    }
    instinct {
        let item""")
    module, _ = compile_pair(text)
    rt = module.build_runtime()
    me = rt._mitosis_engine
    parent = rt._runners[1]
    await me._spawn_clone("Receiver", "Receiver_copy", 1, me._configs["Receiver"], "fixture")
    clone = rt._runners[-1]
    assert clone.name == "Receiver_copy"
    clone.stop()
    await asyncio.sleep(0)
    return dict(parent_channel=parent._listen_channel, clone_channel=clone._listen_channel,
                parent_delivery=getattr(parent, "_delivery", None) is not None,
                clone_delivery=getattr(clone, "_delivery", None) is not None)
