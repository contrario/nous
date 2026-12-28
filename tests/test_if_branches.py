import asyncio
import sys
from types import ModuleType, SimpleNamespace

import pytest

from codegen import generate_python
from parser import parse_nous


@pytest.mark.parametrize("condition,body,expected", [
    ("true", "{ remember n += 1 } else { remember n += 2 }", 1),
    ("false", "{ remember n += 1 } else { remember n += 2 }", 2),
    ("false", "{} else { remember n += 2 }", 2),
    ("true", "{ remember n += 1 } else {}", 1),
    ("true", "{ remember n += 1 }", 1),
    ("false", "{ remember n += 1 }", 0),
    ("true", "{ if false { remember n += 1 } else { remember n += 2 } } else { remember n += 3 }", 2),
    ("false", "{ if false { remember n += 1 } else { remember n += 2 } } else { remember n += 3 }", 3),
])
def test_if_branches(monkeypatch, condition, body, expected):
    program = parse_nous(
        "world Probe { heartbeat = 1s } soul Check { mind: local-ollama @ Tier1 "
        "memory { n: int = 0 } instinct { if " + condition + " " + body +
        " remember n += 10 } heal { on timeout => sleep 1 cycle } }"
    )
    mod = ModuleType("if_probe")
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    exec(compile(generate_python(program), "probe", "exec"), vars(mod))
    soul = mod.Soul_Check(SimpleNamespace())
    asyncio.run(soul.instinct())
    assert soul.n == expected + 10
