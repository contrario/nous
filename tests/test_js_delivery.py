import json
from pathlib import Path
import shutil
import subprocess

import pytest

from codegen_js import generate_javascript
from parser import parse_nous


PROBE = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const [src, mode] = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const timers = new Map();
let id = 0;
const ctx = {
  console: {log(){},warn(){}},
  setInterval(){return 1;}, clearInterval(){},
  setTimeout(fn) {timers.set(++id,fn); return id;},
  clearTimeout(key) {timers.delete(key);}
};
const [build,Channel] = vm.runInNewContext(src + '\n[buildRuntime,NousChannel]',ctx);
const flush = () => new Promise(resolve => setImmediate(resolve));
function expire() {
  const [key,fn] = timers.entries().next().value;
  timers.delete(key);
  fn();
}
async function run() {
  const ch = new Channel('test',1);
  if (mode === 'timeout') {
    const waiting = ch.receive(2);
    expire();
    assert.equal(await waiting,null);
    assert.equal(ch._waiters.length,0);
    await ch.send(7);
    assert.equal(await ch.receive(),7);
    assert.equal(ch.totalReceived,1);
  } else if (mode === 'cancel') {
    const p = ch.receive(5);
    await ch.send(0);
    assert.equal(await p,0);
  } else if (mode === 'fifo') {
    const a=ch.receive(1), b=ch.receive(2);
    expire();
    await ch.send(false);
    assert.equal(await a,null);
    assert.equal(await b,false);
    assert.equal(ch.totalReceived,1);
  } else if (mode === 'full') {
    await ch.send(1);
    await assert.rejects(ch.send(2),/full/);
    assert.equal(ch.totalSent,1);
    assert.equal(await ch.receive(),1);
  } else {
    const rt=build();
    const soul=rt.souls.Receiver, channel=rt.getChannel('Sender_Parcel');
    await flush();
    if (mode === 'second') {
      assert.equal(soul.cycleCount,0);
      assert.equal(channel.totalReceived,1);
      await channel.send({serial:2});
      await flush();
      assert.equal(soul.seen,12);
      assert.equal(soul.cycleCount,1);
      assert.equal(channel.totalReceived,2);
    } else if (mode === 'idle' || mode === 'shutdown') {
      if (mode === 'idle') {
        expire();
        await flush();
        assert.equal(soul.cycleCount,0);
        assert.equal(channel._waiters.length,1);
        await channel.send({serial:9});
        await flush();
        assert.equal(soul.seen,9);
      }
    } else {
      console.log(JSON.stringify({seen:soul.seen,received:channel.totalReceived,cycles:soul.cycleCount}));
      assert.equal(soul.seen,1);
      assert.equal(soul.cycleCount,1);
      assert.equal(channel.totalReceived,1);
      if (mode === 'burst') {
        for(let i=2;i<=10;i++) await channel.send({serial:i});
        await flush();
        assert.equal(soul.cycleCount,10);
        assert.equal(soul.seen,10);
        assert.equal(channel.totalReceived,10);
      }
    }
    rt.stop();
    await flush();
    assert.equal(channel._waiters.length,0);
    await channel.send({serial:99});
    assert.equal((await channel.receive()).serial,99);
  }
  assert.equal(timers.size,0);
}
run().then(()=>console.log('PASS')).catch(e=>{console.error(e);process.exitCode=1;});
"""


@pytest.mark.parametrize("mode", ["timeout", "cancel", "fifo", "full", "first", "burst", "second", "idle", "shutdown"])
def test_js_delivery(mode):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js required")
    text = (Path(__file__).parent / "listener_delivery" / "pair.nous").read_text()
    if mode in {"idle", "shutdown"}:
        text = text.replace("speak Parcel(serial: counter)", "if false { speak Parcel(serial: counter) }")
    if mode == "second":
        text = text.replace("remember seen = item.serial",
                            "let next = listen Sender::Parcel remember seen = item.serial * 10 + next.serial")
    src, marker, _ = generate_javascript(parse_nous(text)).partition("// ═══ Boot")
    assert marker
    result = subprocess.run([node, "-e", PROBE], input=json.dumps([src, mode]), text=True,
                            capture_output=True, timeout=10)
    print(mode, result.stdout.strip())
    assert result.returncode == 0 and result.stdout.endswith("PASS\n"), result.stderr
