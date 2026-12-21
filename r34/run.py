import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from gate import INPUT, PINS, assess, require, target

COMMIT = "279ee8bc79225a5316916db64d449e124aa4c23c"
TREES = {"base": "6371b95b89bc31007dc23050a5b8bd0650442ddb",
         "patched": "cbc2b0add8edda0cd379fbf9ebe3d6d17d9e5664"}


def probe():
    target()
    issues = {}
    if platform.system() != "Linux" or sys.version_info[:2] != (3, 12) or os.geteuid() == 0:
        issues["runtime"] = "Requires non-root Linux and Python 3.12"
    for tool in ("git", "rsync", "bash"):
        if not shutil.which(tool):
            issues[tool] = "missing"
    try:
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp, socket.socket(socket.AF_UNIX) as server:
            server.settimeout(3)
            address = tmp + "/probe"
            server.bind(address)
            server.listen(1)
            with socket.socket(socket.AF_UNIX) as client:
                client.settimeout(3)
                client.connect(address)
                with server.accept()[0] as peer:
                    peer.settimeout(3)
                    client.sendall(b"x")
                    require(peer.recv(1) == b"x", "AF_UNIX round trip")
    except OSError as e:
        issues["AF_UNIX"] = str(e)
    return {"uid": os.geteuid(), "python": platform.python_version(),
            "system": platform.system(), "issues": issues}


def run_side(side, source, out):
    with tempfile.TemporaryDirectory(prefix="n34-", dir="/tmp") as tmp:
        work = Path(tmp)
        src, home, temp, venv = (work / n for n in ("src", "home", "tmp", "env"))
        home.mkdir()
        temp.mkdir()
        env = dict(HOME=str(home), TMPDIR=str(temp), PATH=os.environ["PATH"],
                   LANG="C.UTF-8", TZ="UTC", PYTHONNOUSERSITE="1",
                   GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                   PIP_DISABLE_PIP_VERSION_CHECK="1")

        def git(*args, cwd=src):
            return subprocess.check_output(["git", *args], cwd=cwd, env=env, text=True).strip()

        def run(name, *args, required=True):
            with (out / (side + "." + name)).open("w") as log:
                rc = subprocess.run(args, cwd=src, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=1800).returncode
            require(not required or rc == 0, f"{side}.{name} exited {rc}")
            return rc

        git("clone", "--quiet", "--no-local", "--no-checkout", str(source), str(src), cwd=work)
        git("checkout", "--quiet", "--detach", COMMIT)
        git("remote", "remove", "origin")
        require(git("rev-parse", "HEAD") == COMMIT, "HEAD")
        require(git("rev-parse", "--is-shallow-repository") == "false", "shallow clone")
        require(git("rev-parse", "HEAD^{tree}") == TREES["base"], "base tree")
        tags = git("tag", "--list").splitlines()
        require(set((INPUT / "tags.txt").read_text().splitlines()) <= set(tags), "missing tags")
        (out / (side + ".tags")).write_text("\n".join(tags) + "\n")
        if side == "patched":
            git("apply", "--index", str(INPUT / "R8_32.patch"))
        tree = git("write-tree")
        require(tree == TREES[side], "unexpected staged tree")
        require(len(git("ls-files").splitlines()) == (1746 if side == "base" else 1747), "files")
        require(git("hash-object", "noesis_embeddings.npz") ==
                "7d93151b6d647d52949a63e444cfbf8d1e996215", "embedding blob")
        git("diff", "--exit-code", "--quiet")
        run("venv", sys.executable, "-m", "venv", str(venv))
        py = str(venv / "bin/python")
        env.update(VIRTUAL_ENV=str(venv), PATH=str(venv / "bin") + ":" + env["PATH"])
        run("deps", py, "-m", "pip", "install", "--only-binary=:all:", "-r", str(INPUT / "deps.txt"))
        run("editable", py, "-m", "pip", "install", "--no-build-isolation", "--no-deps", "-e", ".")
        run("pip-check", py, "-m", "pip", "check")
        run("packages", py, "-m", "pip", "list", "--format=json")
        packages = json.loads((out / (side + ".packages")).read_text())
        resolved = {p["name"].lower().replace("_", "-"): p["version"] for p in packages}
        for entry in (INPUT / "deps.txt").read_text().splitlines():
            name, version = entry.split("==")
            require(resolved.get(name.lower().replace("_", "-")) == version, "dependency " + name)
        lint = run("cleanlint", py, "scripts/claim_lint.py", "--config", "claims.toml",
                   "--root", ".", required=False)
        git("diff", "--quiet", "--exit-code")
        xml = out / (side + ".xml")
        rc = run("log", py, "-m", "pytest", "-q", "tests", "--tb=short", "-r", "s",
                 "--junitxml=" + str(xml), required=False)
        decision = assess(side, xml, out / (side + ".cleanlint"), rc, lint)
        decision.update(tree=tree, tags=len(tags))
        return decision


def main():
    source = Path(sys.argv[1]).resolve(strict=True)
    out = Path(sys.argv[2]).resolve()
    require(not out.is_relative_to(source), "use a separate output directory")
    out.mkdir(exist_ok=False)
    report = {"verdict": "HOLD", "preflight": probe(), "commit": COMMIT, "inputs": PINS}

    def save():
        (out / "result.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    save()
    if report["preflight"]["issues"]:
        print(report["preflight"], flush=True)
        return 2
    for side in TREES:
        print("Checking", side, flush=True)
        try:
            report[side] = run_side(side, source, out)
        except Exception as e:
            report[side] = {"ok": False, "error": str(e)}
        print(side, report[side].get("counts"), report[side].get("ok"), flush=True)
        save()
    if all(report[side]["ok"] for side in TREES):
        report["verdict"] = "PAIRED_SUITE_PASS"
        save()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
