import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from lark.exceptions import UnexpectedInput

from codegen import generate_python
from codegen_js import generate_javascript
from parser import parse_nous


def program(body):
    return parse_nous(
        "world Probe { heartbeat = 1s } soul Check { mind: local-ollama @ Tier1 "
        "memory { n: int = 0 } instinct { " + body +
        " } heal { on timeout => sleep 1 cycle } }"
    )


CASES = [
    ("remember n = n + 4 guard n == 4 remember n += 1", 5),
    ("for n in [1,2,3] { remember n += n } guard n == 6 remember n += 1", 7),
    ("if true { let n = 4 remember n += n } remember n += n", 8),
    ("let n = 3 remember n += n", 3),
    ("guard true && true && false remember n += 1", 0),
    ("guard false || false || true remember n += 1", 1),
    ("guard true && true && true && false remember n += 1", 0),
    ("guard false || false || false || true remember n += 1", 1),
    ("guard false || true && false || true remember n += 1", 1),
    ("guard true || false && false remember n += 1", 1),
    ("guard !false && true remember n += 1", 1),
    ("guard false else remember n += 2 remember n += 10", 2),
    ("guard true else remember n += 2 remember n += 10", 10),
    ("guard false else if true { remember n += 3 } else { remember n += 4 } remember n += 10", 3),
    ("guard null == none remember n += 1", 1),
    ("guard none != null else remember n += 2 remember n += 1", 2),
    ("let x = null guard x == null remember n += 1", 1),
    ("guard true || (1 / 0 > 0) remember n += 1", 1),
    ("guard false && (1 / 0 > 0) remember n += 1", 0),
    ("for x in [] { remember n += 7 } remember n += 1", 1),
    ("for x in [1,2,3] { remember n += x }", 6),
    ("for x in [1,2,3] { guard x < 2 else remember n += 4 remember n += x } remember n += 10", 5),
    ("for x in [1,2] { for y in [3,4] { remember n += x * y } }", 21),
    ("for x in [1,2,3] { if x == 2 { remember n += 10 } else { remember n += 1 } }", 12),
    ("if 1 < 2 && 2 < 3 && 3 < 0 { remember n += 5 } else { remember n += 9 }", 9),
    ("let x = if false || false || true { 2 } else { 5 } remember n += x", 2),
]


@pytest.mark.parametrize("body,expected", CASES)
def test_python_cycle(monkeypatch, body, expected):
    mod = ModuleType("control_flow_probe")
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    exec(compile(generate_python(program(body)), "probe", "exec"), vars(mod))
    soul = mod.Soul_Check(SimpleNamespace())
    asyncio.run(soul.instinct())
    assert soul.n == expected


def test_javascript_cycles():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for JavaScript execution")
    sources = []
    for body, _ in CASES:
        prefix, marker, _ = generate_javascript(program(body)).partition("function buildRuntime()")
        assert marker
        sources.append(prefix)
    script = """
const fs = require('node:fs');
const vm = require('node:vm');
(async () => {
    const values = [];
    for (const source of JSON.parse(fs.readFileSync(0, 'utf8'))) {
        const Soul = vm.runInNewContext(source + '\\nSoul_Check', {console: {log(){}}});
        const soul = new Soul({log(){}});
        await soul.instinct();
        values.push(soul.n);
    }
    process.stdout.write(JSON.stringify(values));
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
    result = subprocess.run([node, "-e", script], input=json.dumps(sources),
                            capture_output=True, text=True, timeout=15, check=True)
    assert json.loads(result.stdout) == [expected for _, expected in CASES]


@pytest.mark.parametrize("expr", ["1 < 2 < 0", "1 == 1 != 1", "3 >= 2 > 1"])
def test_chained_comparisons_require_explicit_conjunction(expr):
    with pytest.raises(UnexpectedInput):
        program("guard " + expr)


def test_shipped_risk_guard_javascript():
    path = Path(__file__).resolve().parents[1] / "templates/trading_floor.nous"
    source = generate_javascript(parse_nous(path.read_text(encoding="utf-8")))
    assert "this.shared_exposure < 1.0" in source
    assert "exposure: this.shared_exposure" in source
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for JavaScript execution")
    script = """
(async () => {
    const sent = [];
    let order = null;
    const waits = [];
    globalThis.setTimeout = (fn, delay) => { waits.push(delay); fn(); };
    const soul = new Soul_RiskGuard({
        log(){}, receive: async () => order,
        send: async (name, value) => sent.push([name, value.exposure])
    });
    await soul.instinct();
    order = {quantity: 0.4};
    await soul.instinct();
    order = {quantity: 0.6};
    await soul.instinct();
    process.stdout.write(JSON.stringify([sent, waits.length, soul.shared_exposure]));
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
    prefix, marker, _ = source.partition("function buildRuntime()")
    assert marker
    result = subprocess.run([node, "-"], input=prefix + script, text=True,
                            capture_output=True, timeout=15, check=True)
    assert json.loads(result.stdout) == [[["RiskGuard_RiskAlert", 1]], 1, 1]
