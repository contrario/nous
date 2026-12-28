# In-process cross-world delivery

Use MultiWorldRunner with trusted Python generated from the same NOUS release. Each world owns its runtime and local channels. The runner connects declared routes before starting any world. This is a single-process asyncio transport. It provides no network authentication, persistence or exactly-once guarantee.

## Radar and Command

```python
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
```

Supply async handlers. check_health returns an object with is_critical and message attributes. write_log accepts an entry keyword. Start runner.run_all() in a task, await runner.shutdown() when ready to stop and await the task. The host owns signal handling. Shut down after observing the required work because pending messages are not drained on shutdown.

Watcher sends an Alert addressed to Command. The receiving instinct must start with a qualified listen such as `let alert = listen @Radar::Watcher::Alert`. A single matching destination listener receives the parcel through its normal admission and delivery path. Its local Dispatcher_Response wakes Logger. The registry checks the generated message class and reconstructs the recipient's model. Declared field names, order, types and defaults must match.

Duplicate names, unmatched endpoints, ambiguous wake sources and mismatched contracts prevent startup. Unhandled soul errors stop the multi-world batch. An unbound cross-world send raises an error. Rebuild both worlds together after route or schema changes. Standalone generated snapshots from earlier releases do not contain these bindings. Use the .nous sources. Distributed execution, hot rewiring and clone-specific routes are outside this contract.
