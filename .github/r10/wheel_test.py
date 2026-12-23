from pathlib import Path
from codegen import generate_python
from multiworld import MultiWorldRunner
from parser import parse_nous_file
from validator import validate_program

def configure(check_health, write_log):
    runner = MultiWorldRunner()
    for path in map(Path, ("cross_world_test.nous", "cross_world_command.nous")):
        program = parse_nous_file(path)
        result = validate_program(program)
        if not result.ok:
            raise ValueError(result.errors)
        runner.add_world(path, generate_python(program), program.world.name)
    runner.register_sense("Radar", "check_health", check_health)
    runner.register_sense("Command", "write_log", write_log)
    return runner

import asyncio
from types import SimpleNamespace
import sys
import multiworld


async def test():
    observed = []
    notices = 0
    ready = asyncio.Event()

    async def check_health():
        nonlocal notices
        notices += 1
        return SimpleNamespace(is_critical=True, message="test")

    async def write_log(entry):
        observed.append(entry)
        ready.set()

    runner = configure(check_health, write_log)
    task = asyncio.create_task(runner.run_all())
    try:
        await asyncio.wait_for(ready.wait(), 3)
    finally:
        await runner.shutdown()
        result = await asyncio.wait_for(task, 3)
    assert set(result) == {"Radar", "Command"}
    assert notices == 1 and observed == ["escalate"]
    assert not any(k.startswith("nous_world_") for k in sys.modules)
    assert not list(Path.cwd().glob("*.gen.py"))
    return notices, len(observed)


async def main():
    assert "site-packages" in multiworld.__file__
    totals = await asyncio.gather(*(test() for _ in range(10)))
    print("pairs",len(totals),"health checks",sum(a for a,b in totals),"escalations",sum(b for a,b in totals))


asyncio.run(main())
