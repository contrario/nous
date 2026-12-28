import json
import shutil
import subprocess

import pytest

from codegen_js import generate_javascript
from parser import parse_nous


PROBE = r"""
const vm = require('node:vm');
const assert = require('node:assert/strict');
const [src, mode, method] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const timers = new Map(), calls = [];
let id = 0;
const ctx = {
  console: {log(){}}, AbortController,
  setTimeout(fn, ms) {
    if (ms === 1000) { queueMicrotask(fn); return; }
    timers.set(++id, {fn, ms});
    return id;
  },
  clearTimeout(key) { timers.delete(key); },
  async fetch(url, opts = {}) {
    calls.push(opts);
    const kind = calls.length > 1 && mode !== 'exhaust' ? 'ok' : mode;
    if (kind === 'hang' || mode === 'parallel') return new Promise(() => {});
    if (kind === 'nested' || kind === 'network' || kind === 'exhaust') throw new Error('private');
    const status = kind === 'status' ? 503 : kind === 'empty' ? 204 : 200;
    return {
      status, ok: status < 400,
      headers: {get: () => kind === 'text' ? 'text/plain' : 'application/json'},
      text: async () => 'hello',
      async json() {
        if (kind === 'body') return new Promise(() => {});
        if (kind === 'bad') throw new SyntaxError('private');
        if (status !== 200) throw new Error('unexpected body');
        return {value: 7};
      }
    };
  }
};
const [Runtime, Soul] = vm.runInNewContext(src + '\n[NousRuntime, Soul_Check]', ctx);
const rt = new Runtime(), soul = new Soul(rt);
async function run() {
  if (mode === 'parallel') {
    const first = rt.sense('http_get', {url:'a', timeout:2});
    const second = rt.sense('http_post', {url:'b', timeout:3});
    assert.equal(timers.size, 2);
    assert.deepEqual([...timers.values()].map(t => t.ms), [2000,3000]);
    [...timers.values()][0].fn();
    await assert.rejects(first, {name:'TimeoutError', retryable:true});
    assert.equal(timers.size, 1);
    assert.ok(calls[0].signal.aborted && !calls[1].signal.aborted);
    [...timers.values()][0].fn();
    await assert.rejects(second, {name:'TimeoutError', retryable:false});
    assert.equal(timers.size, 0);
    return;
  }
  if (mode === 'nested') {
    soul.instinct = () => rt.sense('http_post', {url:'x'});
    assert.equal(await soul.heal(new Error('api_error')), false);
    assert.equal(calls.length, 1);
    assert.equal(timers.size, 0);
    return;
  }
  if (mode === 'invalid') {
    for (const timeout of [0, -2, 1.5, '7', null, 2147484]) {
      await assert.rejects(rt.sense('http_get', {url:'x', timeout}), {name:'RangeError'});
    }
    assert.equal(calls.length, 0);
    return;
  }
  if (['text', 'empty', 'ok'].includes(mode)) {
    const p = rt.sense('http_' + method, {url:'x', body:false});
    assert.equal([...timers.values()][0].ms, 30000);
    const data = await p;
    if (mode === 'ok') assert.equal(data.value, 7);
    else assert.equal(data, mode === 'empty' ? null : 'hello');
    if (method === 'post') {
      assert.equal(calls[0].body, 'false');
      assert.equal(calls[0].redirect, 'error');
    }
    assert.equal(calls[0].signal.aborted, false);
  } else {
    const result = soul.instinct().then(() => null, e => e);
    assert.equal([...timers.values()][0].ms, 7000);
    await new Promise(resolve => setImmediate(resolve));
    const timeout = mode === 'hang' || mode === 'body';
    if (timeout) [...timers.values()][0].fn();
    const error = await result;
    assert.ok(error);
    assert.equal(error.name, timeout ? 'TimeoutError' : 'ApiError');
    assert.ok(!error.message.includes('private'));
    assert.equal(soul.n, 0);
    assert.equal(timers.size, 0);
    if (timeout) assert.ok(calls[0].signal.aborted);
    if (mode === 'status') assert.equal(error.status, 503);
    const recovered = await soul.heal(error);
    const success = method === 'get' && mode !== 'exhaust';
    assert.equal(recovered, success);
    assert.equal(soul.n, Number(success));
    assert.equal(calls.length, method === 'post' ? 1 : success ? 2 : 3);
    if (success) assert.notEqual(calls[0].signal, calls[1].signal);
  }
  assert.equal(timers.size, 0);
}
run().then(() => process.stdout.write('PASS')).catch(e => { console.error(e); process.exitCode = 1; });
"""


@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("mode", ["ok", "text", "empty", "hang", "body", "network", "status", "bad", "exhaust"])
def test_http(method, mode):
    probe(method, mode)


@pytest.mark.parametrize("mode", ["invalid", "parallel", "nested"])
def test_http_limits(mode):
    probe("get", mode)


def probe(method, mode):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js required")
    p = parse_nous(
        "world Probe { heartbeat = 15s } soul Check { mind: local-ollama @ Tier1 "
        "memory { n: int = 0 } instinct { let x = sense http_" + method +
        '(url: "https://example.invalid", timeout: 7) remember n += 1 } '
        "heal { on timeout => retry(2, fixed) on api_error => retry(2, fixed) } }"
    )
    src, marker, _ = generate_javascript(p).partition("function buildRuntime()")
    assert marker
    result = subprocess.run([node, "-e", PROBE], input=json.dumps([src, mode, method]),
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and result.stdout == "PASS", result.stderr
