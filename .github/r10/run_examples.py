import json
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path.cwd()
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True)
status={}
with tempfile.TemporaryDirectory() as work:
    for name in ("test_runtime_v2.py", "test_workspace.py", "test_distributed_runtime.py",
                 "test_replay_foundation.py", "tests/test_templates.py",
                 "tests/test_inject_message.py", "tests/test_risk_engine.py"):
        result=subprocess.run([sys.executable, "-B", str(root/name)],cwd=work,timeout=60,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output=result.stdout.decode()
        (dest/(Path(name).stem+".log")).write_text(output)
        status[name]=dict(exit=result.returncode,skipped="(skipped)" in output)
        print(name,status[name],flush=True)
(dest/"status.json").write_text(json.dumps(status,indent=2,sort_keys=True)+"\n")
