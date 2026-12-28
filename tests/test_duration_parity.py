import asyncio
import json
import shutil
import subprocess
import sys
from types import ModuleType, SimpleNamespace

import pytest

from codegen import generate_python
from codegen_js import generate_javascript
from cost_oracle import cost_oracle
from docs_generator import _cost_estimate
from formatter import format_program
from parser import parse_nous


def program(hb="15s", body="sleep 5s", action="sleep 2 cycle"):
    return parse_nous(
        "world Probe { heartbeat = " + hb + " } soul Check { mind: local-ollama @ Tier1 "
        "instinct { " + body + " } heal { on timeout => " + action + " } }"
    )


DURATIONS = [("250ms", 250), ("1500ms", 1500), ("5s", 5000), ("2m", 120000),
             ("1h", 3600000), ("1d", 86400000)]
CASES = [(hb, "guard false else sleep " + d, "sleep " + d, [ms, ms])
         for hb in ("15s", "1500ms") for d, ms in DURATIONS] + [
    ("250ms", "sleep 1s", "sleep 2 cycle", [1000, 500]),
    ("15s", "sleep 2s", "retry(3, exponential)", [2000, 1000, 2000, 4000]),
    ("15s", "sleep 2s", "retry(4, exponential)", [2000, 1000, 2000]),
    ("15s", "sleep 2s", "retry(3, fixed)", [2000, 1000, 1000, 1000]),
]


@pytest.mark.parametrize("hb,body,action,expected", CASES)
def test_python_delays(monkeypatch, hb, body, action, expected):
    mod = ModuleType("timer_probe")
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    exec(compile(generate_python(program(hb, body, action)), "probe", "exec"), vars(mod))
    delays = []

    async def record(seconds):
        delays.append(seconds * 1000)

    attempts = 0

    async def fail():
        nonlocal attempts
        attempts += 1
        if attempts != 2 or not action.startswith("retry(4"):
            raise TimeoutError()

    mod.asyncio = SimpleNamespace(sleep=record)
    soul = mod.Soul_Check(SimpleNamespace())
    asyncio.run(soul.instinct())
    soul.instinct = fail
    assert asyncio.run(soul.heal(TimeoutError())) is (None if action.startswith("retry(3") else True)
    assert delays == expected


def test_js_delays():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js required")
    sources = []
    for hb, body, action, _ in CASES:
        prefix, marker, _ = generate_javascript(program(hb, body, action)).partition("function buildRuntime()")
        assert marker
        sources.append([prefix, action])
    script = r"""
const vm = require('node:vm');
(async () => {
    const results = [];
    for (const [src, action] of JSON.parse(require('node:fs').readFileSync(0,'utf8'))) {
        const delays = [];
        const Soul = vm.runInNewContext(src + '\nSoul_Check', {
            console: {log(){}}, setTimeout(fn, ms) { delays.push(ms); fn(); }
        });
        const soul = new Soul({log(){}});
        await soul.instinct();
        let attempts = 0;
        soul.instinct = async () => {
            if (++attempts !== 2 || !action.startsWith("retry(4")) throw new Error();
        };
        const recovered = await soul.heal(new (class TimeoutError extends Error {})());
        if (recovered === action.startsWith("retry(3")) throw new Error('timeout');
        results.push(delays);
    }
    process.stdout.write(JSON.stringify(results));
})();
"""
    result = subprocess.run([node, "-e", script], input=json.dumps(sources), text=True,
                            capture_output=True, timeout=15, check=True)
    assert json.loads(result.stdout) == [row[-1] for row in CASES]


@pytest.mark.parametrize("hb,ms", DURATIONS)
def test_heartbeat(hb, ms):
    p = program(hb)
    assert f"HEARTBEAT_SECONDS = {ms / 1000:g}\n" in generate_python(p)
    assert f"HEARTBEAT_MS = {ms};" in generate_javascript(p)
    assert cost_oracle(p).heartbeat_seconds == ms / 1000
    assert _cost_estimate(p)["cycles_per_day"] == 86400000 / ms


@pytest.mark.parametrize("action", ["sleep 2 cycle", "sleep 2m"])
def test_format(action):
    p = program(body="guard false else sleep 250ms", action=action)
    source = format_program(p)
    assert "else sleep 250ms" in source and action in source
    assert generate_python(parse_nous(source)) == generate_python(p)


@pytest.mark.parametrize("generate", [generate_python, generate_javascript, cost_oracle, _cost_estimate])
def test_zero_heartbeat(generate):
    with pytest.raises(ValueError, match="heartbeat"):
        generate(program("0ms"))


def test_sense_timeout():
    p = parse_nous('sense ping { http_get: "https://example.invalid" timeout: 7 } world W { heartbeat = 15s }')
    assert "timeout=7" in generate_python(p)


@pytest.mark.parametrize("kwargs", [
    {"body": "sleep 25d"}, {"hb": "25d"}, {"hb": "13d", "action": "sleep 2 cycle"},
    {"action": "sleep 25d"}, {"action": "retry(23, exponential)"},
])
def test_js_timer_range(kwargs):
    with pytest.raises(ValueError, match="2147483647"):
        generate_javascript(program(**kwargs))


def test_js_timer_boundary():
    source = generate_javascript(program("2147483647ms", "sleep 2147483647ms", "retry(22, exponential)"))
    assert "setTimeout(r, 2147483647)" in source
