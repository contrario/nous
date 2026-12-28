import json
import shutil
import subprocess

import pytest

from codegen_js import generate_javascript
from parser import parse_nous


POST = 'sense http_post(url: "https://example.invalid/do")'
GET = 'sense http_get(url: "https://example.invalid/read")'
CASES = [
    (POST, "post"),
    ("let x = " + POST, "post"),
    ("if true { " + POST + " }", "post"),
    ("guard false else " + POST, "guard"),
    ("for i in [1,2] { " + POST + " }", "twice"),
    ("if false { " + POST + " }", "skip"),
    ("remember n += 1", "memory"),
    ('speak Notice(value: "x")', "send"),
    ("let x = listen Peer::Notice", "receive"),
    ("", "read"),
    (GET + " " + POST, "during"),
    (GET + " " + POST, "chain"),
    (POST, "timeout"),
    (POST, "fresh"),
    ("if n == 0 { " + POST + " }", "overlap"),
]

SCRIPT = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const [src, mode] = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
let reads = 0, posts = 0, sends = 0, receives = 0, waits = 0, release;
const pending = new Promise(resolve => { release = resolve; });
const ctx = {
  AbortController, console: {log(){}},
  setTimeout(fn, ms) {
    if (ms === 1000) { waits++; queueMicrotask(fn); }
    else if (mode === 'timeout' && reads === 0 && posts === 1) queueMicrotask(fn);
    return 1;
  },
  clearTimeout() {},
  async fetch(url, opts) {
    if (opts.method === 'POST') {
      posts++;
      if (mode === 'overlap') await pending;
    } else {
      reads++;
      if (mode === 'timeout' && reads === 1) return new Promise(() => {});
      if (reads === 1 || (mode === 'overlap' && reads === 3) || (mode === 'during' && reads === 3)) throw Error('offline');
    }
    return {ok:true, status:204};
  }
};
const [Runtime,Soul] = vm.runInNewContext(src + '\n[NousRuntime,Soul_Check]',ctx);
const rt = new Runtime(), soul = new Soul(rt);
rt.send = async () => { sends++; };
rt.receive = async () => { receives++; return {}; };
async function cycle() {
  try { await soul.instinct(); return true; }
  catch(e) {
    if (mode === 'timeout') assert.equal(e.name, 'TimeoutError');
    if (mode === 'post') {
      assert.equal(e.name, 'ApiError');
      assert.equal(e.retryable, false);
      assert.equal(e.cause.retryable, true);
    }
    return soul.heal(e);
  }
}
async function run() {
  if (mode === 'overlap') {
    const a = cycle();
    soul.n = 1;
    assert.equal(await cycle(), true);
    soul.n = 0;
    release();
    assert.equal(await a, false);
    assert.deepEqual([posts, reads, waits], [1,3,1]);
    return;
  }
  const ok = await cycle();
  const actual = {ok, reads, posts, sends, receives, waits, n:soul.n};
  console.log(JSON.stringify(actual));
  if (mode === 'guard') {
    assert.deepEqual([ok,posts,reads], [true,1,0]);
  } else if (mode === 'read' || mode === 'skip') {
    assert.deepEqual([ok,reads,posts,waits], [true,2,0,1]);
  } else if (mode === 'chain') {
    assert.deepEqual([ok,reads,posts,waits], [true,3,1,1]);
  } else if (mode === 'during') {
    assert.deepEqual([ok,reads,posts,waits], [false,3,1,1]);
  } else {
    assert.equal(posts, mode === 'twice' ? 2 : Number(['post','fresh','timeout'].includes(mode)));
    assert.deepEqual([ok,reads,waits], [false,1,0]);
    assert.equal(sends, Number(mode === 'send'));
    assert.equal(receives, Number(mode === 'receive'));
    assert.equal(soul.n, Number(mode === 'memory'));
    if (mode === 'fresh') {
      assert.equal(await cycle(),true);
      assert.deepEqual([posts,reads], [2,2]);
    }
  }
}
run().then(() => console.log('PASS')).catch(e => {console.error(e);process.exitCode=1;});
"""


@pytest.mark.parametrize("body,mode", CASES)
def test_replay(body, mode):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js required")
    rule = "retry(2, fixed)" + (" then retry" if mode == "chain" else "")
    program = parse_nous(
        "world Probe { heartbeat = 5s } message Notice { value: string } "
        "soul Check { mind: local-ollama @ Tier1 memory { n: int = 0 } instinct { "
        + body + " " + GET + " } heal { on api_error => " + rule + " on timeout => retry } }"
    )
    src, marker, _ = generate_javascript(program).partition("function buildRuntime()")
    assert marker
    result = subprocess.run([node, "-e", SCRIPT], input=json.dumps([src, mode]), text=True,
                            capture_output=True, timeout=10)
    print(mode, result.stdout.strip())
    assert result.returncode == 0 and result.stdout.endswith("PASS\n"), result.stderr
