#!/usr/bin/env python3
"""
NOUS CLI — Νοῦς Command Line Interface v2.0
=============================================
Usage:
    nous compile <file.nous> [-o output.py]
    nous run <file.nous>
    nous validate <file.nous>
    nous typecheck <file.nous>
    nous docker <file.nous> [--tag NAME] [--port PORT]
    nous ast <file.nous> [--json]
    nous evolve <file.nous> [--cycles N] [--save]
    nous nsp <text> [--compress]
    nous info <file.nous>
    nous bridge <file.nous>
    nous version
"""
from __future__ import annotations

import argparse
# __cost_cap_phase3b_cli_import_v1__
from cli_dossier import build_dossier_parser, cmd_dossier
# __session77_cli_dossier_spec_wiring_v1__
from cli_dossier_spec import build_dossier_spec_parser, cmd_dossier_spec
from cli_conformance import build_conformance_parser, cmd_conformance  # __session96_cli_conformance_import_v1__
from cli_vsa import build_vsa_parser, cmd_vsa  # __s157_u3_cli_vsa_import_v1__
from cli_verify_release import build_verify_release_parser, cmd_verify_release  # __s167_p2_cli_verify_release_import_v1__
from cli_ndec import build_ndec_parser, cmd_ndec  # __s147_u3b_cli_ndec_import_v1__
from cli_verify_sequence import build_verify_sequence_parser, cmd_verify_sequence  # __phase2_stage6_cli_wiring_v1__
from cli_verify_coverage import build_verify_coverage_parser, cmd_verify_coverage  # __s114_coverage_cli_v1__
from cli_verify_cost import build_verify_cost_parser, cmd_verify_cost  # __s170_leg6b_verify_cost_v1__
# __session77_cli_skill_export_wiring_v1__
from cli_skill_export import build_skill_export_parser, cmd_skill_export
from cli_prices import build_prices_parser, cmd_prices
# __cost_cap_phase3c_cli_import_v1__
from cli_emit_smt import build_emit_smt_parser, cmd_emit_smt
from cli_continuity import build_continuity_parser, cmd_continuity  # __s177_p1_cli_continuity_import_v1__
# __cost_cap_phase4_cli_import_v1__
# (verify subparser is integrated into existing cmd_verify;
#  cli_verify module imports happen lazily inside the function)
import json
import os
import py_compile
import subprocess
import sys
from conformance_verifier import StrictJsonError as _S7B_SJE  # __s7b_b_catch_v1__
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

from parser import parse_nous_file
from validator import validate_program
from codegen import generate_python
from typechecker import typecheck_program
from replay_cli import cmd_replay

# __cc_version_cli_v1__
from _version import __version__ as VERSION
BANNER = r"""
  _   _  ___  _   _ ____
 | \ | |/ _ \| | | / ___|
 |  \| | | | | | | \___ \
 | |\  | |_| | |_| |___) |
 |_| \_|\___/ \___/|____/   v{version}

 The Living Language — Noosphere Project
""".format(version=VERSION)


def _parse_and_validate(source: Path, typecheck: bool = True) -> tuple:
    t0 = time.perf_counter()
    print(f"[1/4] Parsing {source.name}...")
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return None, None, None, 1
    world_name = program.world.name if program.world else "Unknown"
    print(f"      World: {world_name} | {len(program.souls)} souls | {len(program.messages)} messages")

    print("[2/4] Validating laws...")
    vresult = validate_program(program)
    for w in vresult.warnings:
        print(f"      {w}")
    if not vresult.ok:
        for e in vresult.errors:
            print(f"      {e}")
        print(f"\nValidation FAILED: {len(vresult.errors)} errors")
        return None, None, None, 1
    print(f"      Validation PASS")

    if typecheck:
        print("[3/4] Type checking...")
        tresult = typecheck_program(program)
        for w in tresult.warnings:
            print(f"      {w}")
        if not tresult.ok:
            for e in tresult.errors:
                print(f"      {e}")
            print(f"\nType check FAILED: {len(tresult.errors)} errors")
            return None, None, None, 1
        tc_info = f"{len(tresult.warnings)} warnings" if tresult.warnings else "clean"
        print(f"      Type check PASS ({tc_info})")
    else:
        tresult = None

    elapsed = time.perf_counter() - t0
    return program, vresult, tresult, elapsed


def cmd_compile(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1

    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result

    target = getattr(args, "target", "python")
    if target in ("js", "wasm"):
        print(f"[4/4] Generating JavaScript...")
        from codegen_js import generate_javascript
        code = generate_javascript(program)
        out_path = Path(args.output) if args.output else source.with_suffix(".mjs" if target == "js" else ".html")
        if target == "wasm":
            from wasm_builder import build_html
            out_path_final = Path(args.output) if args.output else None
            result_path = build_html(program, out_path_final)
            print(f"      Output: {result_path}")
            elapsed = result if isinstance(result, float) else 0
            print(f"\n\u2713 Built in {elapsed:.2f}s")
            return 0
        out_path.write_text(code, encoding="utf-8")
        print(f"      Output: {out_path} ({len(code.splitlines())} lines)")
        elapsed = result if isinstance(result, float) else 0
        print(f"\n\u2713 Compiled in {elapsed:.2f}s")
        return 0
    print("[4/4] Generating Python...")
    from codegen import assert_no_undefined_names, CodegenSemanticError  # __session85_undefined_gate_cli_v1__
    try:
        code = generate_python(program)
        assert_no_undefined_names(code, str(source))
    except CodegenSemanticError as _gate_err:
        print(f"      semantic gate FAIL: CodegenSemanticError: {_gate_err}", file=sys.stderr)
        return 1
    from codegen import undefined_name_gate_available  # __s497_w1_gate_skip_honest_v1__
    if undefined_name_gate_available():
        print("      undefined-name gate PASS")
    else:
        print("      undefined-name gate SKIPPED (pyflakes not installed)")
    out_path = Path(args.output) if args.output else source.with_suffix(".py")
    out_path.write_text(code, encoding="utf-8")

    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
        f.write(code)
        tmp = f.name
    try:
        py_compile.compile(tmp, doraise=True)
        print(f"      py_compile PASS")
    except py_compile.PyCompileError as e:
        print(f"      py_compile FAIL: {e}")
        return 1
    finally:
        os.unlink(tmp)

    print(f"      Output: {out_path} ({len(code.splitlines())} lines)")
    elapsed = result if isinstance(result, float) else 0
    print(f"\n✓ Compiled in {elapsed:.2f}s")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    hot = getattr(args, "hot", False)
    mode = getattr(args, "mode", "dry-run")
    cycles = getattr(args, "cycles", 3)
    budget = getattr(args, "budget", 0.33)
    if hot:
        return _run_hot_reload(source)
    try:
        from nous_ast_runner import run_program
        from parser import parse_nous_file as _gate_parse  # __session86_gate_run_hotreload_v1__
        from codegen import generate_python as _gate_gen
        from codegen import assert_no_undefined_names as _gate_assert
        from codegen import CodegenSemanticError as _GateErr
        try:
            _gate_assert(_gate_gen(_gate_parse(source)), str(source))
        except _GateErr as _gate_exc:
            print(f"semantic gate FAIL: CodegenSemanticError: {_gate_exc}", file=sys.stderr)
            return 1
        run_program(str(source), mode=mode, max_cycles=cycles, daily_budget=budget, emit_trace=getattr(args, "emit_trace", False), consult_memory=getattr(args, "consult_memory", False), apply_remedy=getattr(args, "apply_remedy", False))  # __nous_n2b_cli_thread_v1__  # __s107_u5_cli_thread_v1__  # __s111_u6_cli_thread_v1__
        return 0
    except KeyboardInterrupt:
        print("\n\nWorld stopped by user.")
        return 0
    except _S7B_SJE as _s7b_e:  # __s7b_b_catch_v1__
        print("REFUSED: " + str(_s7b_e), file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Runtime error: {e}", file=sys.stderr)
        return 1


def _run_hot_reload(source: Path) -> int:
    """Run with hot reload: watches source, swaps souls on change."""
    import asyncio
    from parser import parse_nous
    from validator import NousValidator
    from codegen import NousCodeGen
    import importlib.util
    import tempfile
    import py_compile as _pyc

    print(f"\n  ═══ NOUS Hot Reload Mode ═══")
    print(f"  Source:  {source}")
    print(f"  Edit {source.name}, save, and souls swap live.")
    print(f"  Press Ctrl+C to stop.\n")

    src_text = source.read_text(encoding="utf-8")
    program = parse_nous(src_text)
    v = NousValidator(program)
    vr = v.validate()
    if not vr.ok:
        for e in vr.errors:
            print(f"  ERROR: {e}")
        return 1

    cg = NousCodeGen(program)

    from codegen import assert_no_undefined_names as _gate_assert  # __session86_gate_hotreload_v1__
    from codegen import CodegenSemanticError as _GateErr
    try:
        code = cg.generate()
        _gate_assert(code, str(source), required=True)
    except _GateErr as _gate_exc:
        print(f"  semantic gate FAIL: CodegenSemanticError: {_gate_exc}")
        return 1

    tmp = tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False,
                                      dir=str(source.parent), prefix="_hot_init_")
    tmp.write(code)
    tmp.close()
    tmp_path = Path(tmp.name)

    try:
        _pyc.compile(str(tmp_path), doraise=True)
    except _pyc.PyCompileError as e:
        print(f"  Compile FAILED: {e}")
        tmp_path.unlink(missing_ok=True)
        return 1

    spec = importlib.util.spec_from_file_location("_hot_init", str(tmp_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tmp_path.unlink(missing_ok=True)

    if not hasattr(mod, 'build_runtime'):
        print("  Error: generated code has no build_runtime()")
        return 1

    from runtime import UnpriceableSoulModel  # __s366_hot_refusal_v1__
    try:
        rt = mod.build_runtime()
    except UnpriceableSoulModel as exc:
        print(f"Error: cannot build the runtime: {exc}", file=sys.stderr)
        return 1

    from hot_reload_engine import HotReloadEngine
    hr = HotReloadEngine(rt, source, poll_interval=2.0)
    rt._hot_reload_engine = hr

    world_name = program.world.name if program.world else "Unknown"
    print(f"  World:   {world_name}")
    print(f"  Souls:   {len(program.souls)}")
    print(f"  Hot reload active (polling every 2s)\n")

    try:
        asyncio.run(rt.run())
    except KeyboardInterrupt:
        print("\n\n  World stopped by user.")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    result = validate_program(program)
    print(result.summary())
    return 0 if result.ok else 1


def cmd_typecheck(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    vresult = validate_program(program)
    if not vresult.ok:
        print("Validation FAILED — cannot type check")
        for e in vresult.errors:
            print(f"  {e}")
        return 1
    tresult = typecheck_program(program)
    print(tresult.summary())
    return 0 if tresult.ok else 1


def cmd_docker(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1

    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result

    world_name = program.world.name if program.world else "nous_app"
    tag = args.tag or world_name.lower().replace(" ", "_")
    port = args.port or 8080

    print("[4/4] Generating Docker artifacts...")
    code = generate_python(program)
    out_dir = source.parent / "docker"
    out_dir.mkdir(exist_ok=True)

    app_py = out_dir / "app.py"
    app_py.write_text(code, encoding="utf-8")

    soul_names = [s.name for s in program.souls]
    soul_senses: list[str] = []
    for s in program.souls:
        soul_senses.extend(s.senses)
    unique_senses = sorted(set(soul_senses))

    env_vars: dict[str, str] = {}
    if program.world and program.world.config:
        for k, v in program.world.config.items():
            env_vars[k.upper()] = str(v)

    dockerfile = _generate_dockerfile(tag, port)
    (out_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8")

    compose = _generate_compose(tag, port, env_vars)
    (out_dir / "docker-compose.yml").write_text(compose, encoding="utf-8")

    requirements = "pydantic>=2.0\nhttpx>=0.25\n"
    (out_dir / "requirements.txt").write_text(requirements, encoding="utf-8")

    healthcheck = _generate_healthcheck(port, world_name, soul_names)
    (out_dir / "healthcheck.py").write_text(healthcheck, encoding="utf-8")

    env_file = "\n".join(f"{k}={v}" for k, v in env_vars.items()) + "\n" if env_vars else ""
    (out_dir / ".env").write_text(env_file, encoding="utf-8")

    print(f"      Output: {out_dir}/")
    print(f"        Dockerfile          (multi-stage)")
    print(f"        docker-compose.yml  (tag: {tag})")
    print(f"        app.py              ({len(code.splitlines())} lines)")
    print(f"        requirements.txt")
    print(f"        healthcheck.py")
    if env_vars:
        print(f"        .env                ({len(env_vars)} vars)")
    print(f"\n✓ Docker artifacts generated")
    print(f"\n  Build:  cd {out_dir} && docker compose build")
    print(f"  Run:    cd {out_dir} && docker compose up -d")
    print(f"  Health: curl http://localhost:{port}/health")
    return 0


def _generate_dockerfile(tag: str, port: int) -> str:
    return f"""# NOUS Generated Dockerfile — {tag}
# Multi-stage build for minimal runtime image

# ── Stage 1: Dependencies ──
FROM python:3.12-slim AS deps
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Stage 2: Runtime ──
FROM python:3.12-slim AS runtime
WORKDIR /app

COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

COPY app.py .
COPY healthcheck.py .

ENV PYTHONUNBUFFERED=1
ENV NOUS_PORT={port}

EXPOSE {port}

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \\
    CMD python healthcheck.py || exit 1

CMD ["python", "app.py"]
"""


def _generate_compose(tag: str, port: int, env_vars: dict[str, str]) -> str:
    env_section = ""
    if env_vars:
        env_lines = "\n".join(f"      {k}: ${{{k}}}" for k in env_vars)
        env_section = f"\n    environment:\n{env_lines}"

    return f"""# NOUS Generated docker-compose.yml
version: "3.9"

services:
  nous-{tag}:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: nous-{tag}
    ports:
      - "{port}:{port}"
    restart: unless-stopped
    env_file:
      - .env{env_section}
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
"""


def _generate_healthcheck(port: int, world_name: str, soul_names: list[str]) -> str:
    return f"""#!/usr/bin/env python3
\"\"\"NOUS Health Check — {world_name}\"\"\"
from __future__ import annotations

import asyncio
import json
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ.get("NOUS_PORT", {port}))
WORLD = "{world_name}"
SOULS = {soul_names}


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/health":
            body = json.dumps({{
                "status": "healthy",
                "world": WORLD,
                "souls": SOULS,
            }})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body.encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


if __name__ == "__main__":
    import urllib.request
    try:
        r = urllib.request.urlopen(f"http://localhost:{{PORT}}/health", timeout=5)
        data = json.loads(r.read())
        if data.get("status") == "healthy":
            sys.exit(0)
    except Exception:
        pass
    sys.exit(1)
"""


def cmd_ast(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    data = program.model_dump(exclude_none=True)
    if args.json:
        print(json.dumps(data, indent=2, default=str))
    else:
        _print_ast(data)
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    from aevolver import Aevolver
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    result = validate_program(program)
    if not result.ok:
        print("Validation FAILED — cannot evolve")
        for e in result.errors:
            print(f"  {e}")
        return 1
    evo = Aevolver(program)
    print(f"═══ NOUS Evolution — {program.world.name} ═══")
    print(f"Cycles: {args.cycles}\n")
    for i in range(args.cycles):
        report = evo.evolve()
        for c in report.cycles:
            status = "✓" if c.accepted else "✗"
            print(f"  [{i+1}/{args.cycles}] {c.soul_name}: {status} fitness {c.parent_fitness:.3f} → {c.child_fitness:.3f}")
            for m in c.mutations:
                print(f"         {m.gene_name}: {m.old_value} → {m.new_value}")
    print("\nFinal DNA:")
    for soul in program.souls:
        if soul.dna and soul.dna.genes:
            print(f"  {soul.name}:")
            for g in soul.dna.genes:
                print(f"    {g.name}: {g.value}")
    if args.save:
        history_path = source.with_suffix(".evolution.json")
        evo.export_history(history_path)
        print(f"\nHistory saved: {history_path}")
    return 0


def cmd_nsp(args: argparse.Namespace) -> int:
    from nsp import create_nsp_parser
    nsp_parser = create_nsp_parser()
    text = args.text
    if args.compress:
        pairs = {}
        for item in text.split(","):
            item = item.strip()
            if "=" in item:
                k, v = item.split("=", 1)
                try:
                    v = float(v) if "." in v else int(v)
                except ValueError:
                    pass
                pairs[k.strip()] = v
        print(nsp_parser.compress(pairs))
        return 0
    tokens = nsp_parser.extract_all(text)
    if not tokens:
        print("No NSP tokens found.")
        return 1
    for t in tokens:
        print(f"Raw:      {t.raw}")
        print(f"Parsed:   {t.to_dict()}")
        print(f"Expanded: {t.to_prompt_expansion()}")
        print(f"Savings:  {t.token_savings['savings_pct']}%")
        if not t.valid:
            print(f"Errors:   {t.errors}")
        print()
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    result = validate_program(program)
    w = program.world
    print(f"═══ NOUS Program Info ═══")
    print(f"File:       {source.name}")
    print(f"World:      {w.name if w else 'None'}")
    print(f"Heartbeat:  {w.heartbeat if w else 'N/A'}")
    print(f"Status:     {'VALID' if result.ok else 'INVALID'}")
    if w and w.laws:
        print(f"\nLaws ({len(w.laws)}):")
        for law in w.laws:
            print(f"  {law.name} = {law.expr}")
    print(f"\nMessages ({len(program.messages)}):")
    for msg in program.messages:
        fields = ", ".join(f"{f.name}:{f.type_expr}" for f in msg.fields)
        print(f"  {msg.name}({fields})")
    print(f"\nSouls ({len(program.souls)}):")
    for soul in program.souls:
        mind = f"{soul.mind.model} @ {soul.mind.tier.value}" if soul.mind else "none"
        senses = len(soul.senses)
        mem = len(soul.memory.fields) if soul.memory else 0
        genes = len(soul.dna.genes) if soul.dna else 0
        heals = len(soul.heal.rules) if soul.heal else 0
        print(f"  {soul.name}: mind={mind} | {senses} senses | {mem} memory | {genes} genes | {heals} heal rules")
    # __NERVE_DISPATCH_CLI_v1__
    if program.nervous_system:
        from ast_nodes import iter_route_edges
        edges = list(iter_route_edges(program.nervous_system))
        print(f"\nNervous System ({len(program.nervous_system.routes)} routes, {len(edges)} edges):")
        for src, tgt, kind in edges:
            print(f"  {src} → {tgt}  [{kind}]")
    if program.evolution:
        print(f"\nEvolution: {len(program.evolution.mutations)} mutation targets")
    if program.perception:
        print(f"\nPerception: {len(program.perception.rules)} event rules")
    return 0


def cmd_bridge(args: argparse.Namespace) -> int:
    from bridge import NoosphereBridge
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    try:
        program = parse_nous_file(source)
    except Exception as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    result = validate_program(program)
    if not result.ok:
        print("Validation FAILED")
        for e in result.errors:
            print(f"  {e}")
        return 1
    bridge = NoosphereBridge(program)
    report = bridge.analyze()
    print(report)
    return 0


def cmd_debug(args: argparse.Namespace) -> int:
    from debugger import debug_file
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    debug_file(source)
    return 0


def cmd_shell(args: argparse.Namespace) -> int:
    from repl import start_repl
    file_path = args.file if hasattr(args, "file") and args.file else None
    start_repl(file_path)
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    from test_runner import cmd_test as _cmd_test
    return _cmd_test(args.file)


def cmd_watch(args: argparse.Namespace) -> int:
    from watcher import watch_file
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    output = Path(args.output) if args.output else None
    watch_file(source, output=output, interval=args.interval)
    return 0


def cmd_profile(args: argparse.Namespace) -> int:
    from profiler import cmd_profile as _cmd_profile
    return _cmd_profile(args.file)


def cmd_plugins(args: argparse.Namespace) -> int:
    from plugin_manager import cmd_plugins as _cmd_plugins
    plugin_args = [args.subcmd] if args.subcmd else ["list"]
    if hasattr(args, "file") and args.file:
        plugin_args.append(args.file)
    return _cmd_plugins(plugin_args)


def cmd_pkg(args: argparse.Namespace) -> int:
    from stdlib_manager import cmd_pkg as _cmd_pkg
    pkg_args = [args.subcmd] if args.subcmd else []
    if hasattr(args, "target") and args.target:
        pkg_args.append(args.target)
    return _cmd_pkg(pkg_args)






def cmd_crossworld(args: argparse.Namespace) -> int:
    from cross_world import check_cross_world, print_cross_world_report
    result = check_cross_world(args.files)
    print_cross_world_report(result)
    return 0 if result.ok else 1

def cmd_bench(args: argparse.Namespace) -> int:
    from benchmarks import bench_cli
    return bench_cli(args.file, save_bl=args.save_baseline, json_out=args.json, runs=args.runs)

def cmd_docs(args: argparse.Namespace) -> int:
    from docs_generator import generate_docs_file
    out = generate_docs_file(args.file, args.output)
    print(f'Documentation generated: {out}')
    return 0

def cmd_fmt(args: argparse.Namespace) -> int:
    from formatter import fmt_file
    path = args.file
    if args.check:
        _, changed = fmt_file(path, check=True)
        if changed:
            print(f'Would reformat {path}')
            return 1
        print(f'{path} — already formatted')
        return 0
    formatted, changed = fmt_file(path, write=args.write)
    if args.write:
        if changed:
            print(f'Reformatted {path}')
        else:
            print(f'{path} — no changes')
    else:
        print(formatted)
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from workspace import open_workspace, Workspace, WorkspaceConfig, load_config, init_workspace, print_workspace_report
    from codegen import generate_python
    ws = open_workspace()
    if ws is None:
        print("Error: no nous.toml found. Run 'nous init' first.", file=sys.stderr)
        return 1
    result = ws.build()
    print_workspace_report(result)
    if not result.ok:
        return 1
    if result.merged:
        code = generate_python(result.merged)
        out_dir = ws.config.root / ws.config.output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{ws.config.name.replace('-', '_')}.py"
        out_path.write_text(code, encoding="utf-8")
        import py_compile, tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
            f.write(code)
            tmp = f.name
        try:
            py_compile.compile(tmp, doraise=True)
            print(f"\n  py_compile PASS")
        except py_compile.PyCompileError as e:
            print(f"\n  py_compile FAIL: {e}")
            return 1
        finally:
            os.unlink(tmp)
        print(f"  Output: {out_path} ({len(code.splitlines())} lines)")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    from workspace import init_workspace
    target = Path(args.directory) if args.directory else Path.cwd()
    name = args.name or target.name
    entry = args.entry or None
    toml_path = init_workspace(target, name=name, entry=entry)
    print(f"Initialized NOUS workspace: {toml_path}")
    return 0



def cmd_migrate(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    if source.suffix == ".py":
        from migrate_v2 import migrate_python, print_migration_report
        output = Path(args.output) if args.output else source.with_suffix(".nous")
        result = migrate_python(source, output)
        print_migration_report(result)
        if result.ok:
            print(f"\nOutput: {output}")
            return 0
        return 1
    else:
        from nous_migrate_config import migrate_file, migrate_directory  # __pkg001_s475_cli_v1__
        if source.is_dir():
            output = Path(args.output) if args.output else None
            report = migrate_directory(source, output)
            print(report)
        else:
            soul = migrate_file(source)
            if soul:
                if args.output:
                    Path(args.output).write_text(soul, encoding="utf-8")
                    print(f"Written: {args.output}")
                else:
                    print(soul)
            else:
                print(f"Could not migrate: {source}")
                return 1
        return 0


def cmd_viz(args: argparse.Namespace) -> int:
    from visualizer import visualize_file, visualize_workspace
    output = Path(args.output) if args.output else None
    try:
        if args.file:
            source = Path(args.file)
            if not source.exists():
                print(f"Error: file not found: {source}", file=sys.stderr)
                return 1
            out = visualize_file(source, output)
        else:
            out = visualize_workspace(output)
        print(f"Visualization generated: {out}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_create(args: argparse.Namespace) -> int:
    from natural_lang import generate_from_description, print_generation_report
    description = args.description
    use_llm = not args.template_only
    result = generate_from_description(description, use_llm=use_llm)
    print_generation_report(result)
    if result.ok:
        print(f"\n  Generated source:\n")
        for line in result.source.splitlines():
            print(f"    {line}")
        if args.output:
            out = Path(args.output)
            out.write_text(result.source, encoding="utf-8")
            print(f"\n  Written to: {out}")
    return 0 if result.ok else 1


# __governance_lint_verify_integration_v1__
def _verify_pricing(args: Any) -> Any:  # __s364_p2_cli_pricing_v1__
    from pricing import load_pricing
    custom = getattr(args, "prices", None)
    try:
        if custom and not Path(custom).is_file():
            raise FileNotFoundError(f"--prices path is not a file: {custom}")
        return load_pricing(Path(custom) if custom else None)
    except Exception as exc:
        print(f"Error: pricing table could not be loaded ({type(exc).__name__}): {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


def cmd_verify(args: argparse.Namespace) -> int:
    # __cost_cap_phase4_cmd_verify_smt_delegate_v1__
    if getattr(args, "smt", False):
        from cli_verify import cmd_verify as cmd_verify_smt
        return cmd_verify_smt(args)
    # __s147_u3b_verify_ndec_detect_v1__
    if str(getattr(args, "file", "")).endswith(".ndec"):
        import ndec as _ndec
        return _ndec.verify_ndec_file(args.file)
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result
    from verifier import verify_program, print_verification_report
    world_name = program.world.name if program.world else "Unknown"
    vresult = verify_program(program, _verify_pricing(args))  # __s364_p2_cli_verify_v1__
    print_verification_report(vresult, world_name)
    verify_ok = vresult.ok
    skip_lint = getattr(args, "no_lint", False)
    lint_strict = getattr(args, "lint_strict", False)
    lint_error_on = getattr(args, "lint_error_on", None)
    lint_ok = True
    if not skip_lint:
        from governance_lint import (
            GovernanceLinter,
            _parse_rule_codes,
            render_text,
        )
        try:
            elevated_codes = _parse_rule_codes(lint_error_on)
        except ValueError as exc:
            print(f"verify: {exc}", file=sys.stderr)
            return 2
        linter = GovernanceLinter()
        report = linter.lint_file(str(source))
        print()
        print(render_text(report))
        elevated = tuple(
            i for i in report.issues
            if i.severity != "error" and i.rule in elevated_codes
        )
        if elevated:
            print()
            print(f"Elevated: {len(elevated)} issue(s) promoted to error via --lint-error-on")
            for i in elevated:
                pol = f"[{i.policy}]" if i.policy else ""
                print(f"  ELEV {i.rule} {pol} {i.message}")
        lint_ok = (
            not report.has_errors
            and not elevated
            and not (lint_strict and report.has_warnings)
        )
    if verify_ok and lint_ok:
        return 0
    return 1


def cmd_selfcompile(args: argparse.Namespace) -> int:
    from self_compiler import cmd_self_compile
    sc_args = list(args.files)
    if args.target:
        sc_args.extend(["--target", args.target])
    if args.output:
        sc_args.extend(["-o", args.output])
    return cmd_self_compile(sc_args)


def cmd_wasm(args: argparse.Namespace) -> int:
    from wasm_builder import build_wasm_target
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    output = Path(args.output) if args.output else None
    target = args.target or "html"
    try:
        out = build_wasm_target(source, output, target=target)
        print(f"WASM build complete: {out}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_lsp(args: argparse.Namespace) -> int:
    if hasattr(args, "subcmd") and args.subcmd == "check":
        target = args.target if hasattr(args, "target") and args.target else None
        if not target:
            print("Usage: nous lsp check <file.nous>", file=sys.stderr)
            return 1
        from lsp_server import check_file
        diags, actions = check_file(target)
        print(f"Diagnostics ({len(diags)}):")
        for d in diags:
            sev = {1: "ERROR", 2: "WARN", 3: "INFO", 4: "HINT"}.get(d["severity"], "?")
            line = d["range"]["start"]["line"] + 1
            print(f"  line {line:3d} [{sev:5s}] {d['code']}: {d['message']}")
        print(f"\nCode Actions ({len(actions)}):")
        for a in actions:
            print(f"  → {a['title']}")
        errors = [d for d in diags if d["severity"] == 1]
        return 1 if errors else 0
    else:
        from lsp_server import run_lsp
        run_lsp()
        return 0


def cmd_version(_args: argparse.Namespace) -> int:
    print(BANNER)
    return 0


def _print_ast(data: dict | list | object, indent: int = 0) -> None:
    prefix = "  " * indent
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                print(f"{prefix}{k}:")
                _print_ast(v, indent + 1)
            else:
                print(f"{prefix}{k}: {v}")
    elif isinstance(data, list):
        for i, item in enumerate(data):
            if isinstance(item, dict):
                name = item.get("name", item.get("kind", f"[{i}]"))
                print(f"{prefix}- {name}:")
                _print_ast(item, indent + 1)
            else:
                print(f"{prefix}- {item}")
    else:
        print(f"{prefix}{data}")



def cmd_noesis(args: argparse.Namespace) -> int:
    sub_args = [sys.executable, str(Path(__file__).parent / "noesis_cli_noesis.py")]
    sub_args.append(args.noesis_command)
    if args.noesis_command == "search" and hasattr(args, "query"):
        sub_args.append(args.query)
        if hasattr(args, "top_k") and args.top_k:
            sub_args.extend(["--top-k", str(args.top_k)])
    elif args.noesis_command == "think" and hasattr(args, "query"):
        sub_args.append(args.query)
    elif args.noesis_command == "gaps" and hasattr(args, "limit") and args.limit:
        sub_args.extend(["--limit", str(args.limit)])
    elif args.noesis_command == "evolve" and hasattr(args, "save") and args.save:
        sub_args.append("--save")
    elif args.noesis_command == "export" and hasattr(args, "json_export") and args.json_export:
        sub_args.append("--json")
    try:
        result = subprocess.run(sub_args, cwd=str(Path(__file__).parent))
        return result.returncode
    except FileNotFoundError:
        print("Error: noesis_cli_noesis.py not found", file=sys.stderr)
        return 1

def cmd_dream(args: argparse.Namespace) -> int:
    """Dream system analysis."""
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result
    dream_souls = [s for s in program.souls if s.dream_system is not None]
    if not dream_souls:
        print("No souls with dream_system blocks found.")
        return 0
    world_name = program.world.name if program.world else "Unknown"
    print(f"\n  \u2550\u2550\u2550 NOUS Dream Analysis \u2014 {world_name} \u2550\u2550\u2550")
    print()
    from verifier import verify_program
    vresult = verify_program(program, _verify_pricing(args))  # __s364_p2_cli_dream_v1__
    for soul in dream_souls:
        ds = soul.dream_system
        dm = f"{ds.dream_mind.model}@{ds.dream_mind.tier.value}" if ds.dream_mind else "default"
        print(f"  \u2500\u2500 {soul.name} \u2500\u2500")
        print(f"  Enabled:          {ds.enabled}")
        print(f"  Dream mind:       {dm}")
        print(f"  Idle trigger:     {ds.trigger_idle_sec}s")
        print(f"  Max cache:        {ds.max_cache}")
        print(f"  Depth:            {ds.speculation_depth}")
        print()
    dream_items = [i for i in vresult.items if i.category == "dream"]
    if dream_items:
        print("  \u2500\u2500 Verification \u2500\u2500")
        for item in dream_items:
            icon = {"PROVEN": "\u2713", "WARNING": "\u26a0", "INFO": "\u2139", "ERROR": "\u2717"}.get(item.severity, "?")
            print(f"  {icon} [{item.code}] {item.message}")
        print()
    verified = len([i for i in dream_items if i.severity == "PROVEN"])
    errors = len([i for i in dream_items if i.severity == "ERROR"])
    print(f"  \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")
    print(f"  {len(dream_souls)} soul(s) with dream system | {verified} verified, {errors} errors")
    return 1 if errors else 0


def cmd_immune(args: argparse.Namespace) -> int:
    """Immune system analysis — show adaptive recovery config."""
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result

    immune_souls = [s for s in program.souls if s.immune_system is not None]
    if not immune_souls:
        print("No souls with immune_system blocks found.")
        return 0

    world_name = program.world.name if program.world else "Unknown"
    print(f"\n  ═══ NOUS Immune Analysis — {world_name} ═══")
    print()

    from verifier import verify_program
    vresult = verify_program(program, _verify_pricing(args))  # __s364_p2_cli_immune_v1__

    for soul in immune_souls:
        im = soul.immune_system
        has_mitosis = soul.mitosis is not None
        has_heal = soul.heal is not None
        print(f"  ── {soul.name} ──")
        print(f"  Adaptive recovery:   {im.adaptive_recovery}")
        print(f"  Share with clones:   {im.share_with_clones}")
        print(f"  Antibody lifespan:   {im.antibody_lifespan}")
        print(f"  Has heal block:      {has_heal}")
        print(f"  Has mitosis:         {has_mitosis}")
        if has_mitosis:
            print(f"  Max clones:          {soul.mitosis.max_clones}")
        print()

    immune_items = [i for i in vresult.items if i.category == "immune"]
    if immune_items:
        print("  ── Verification ──")
        for item in immune_items:
            icon = {"ERROR": "\u2717", "WARNING": "\u26a0", "INFO": "\u2139", "PROVEN": "\u2713"}.get(item.severity, "?")
            print(f"  {icon} [{item.code}] {item.message}")
        print()

    verified = len([i for i in immune_items if i.severity == "PROVEN"])
    errors = len([i for i in immune_items if i.severity == "ERROR"])
    warnings = len([i for i in immune_items if i.severity == "WARNING"])
    print(f"  ══════════════════════════════════════")
    print(f"  {len(immune_souls)} soul(s) with immune system")
    print(f"  Verification: {verified} verified, {warnings} warnings, {errors} errors")
    return 1 if errors else 0









def cmd_consciousness(args: Any) -> None:
    """Show consciousness/self-reflection analysis."""
    from parser import parse_nous
    from validator import NousValidator
    from verifier import NousVerifier
    source = Path(args.file).read_text()
    program = parse_nous(source)
    validator = NousValidator(program)
    val_result = validator.validate()
    for e in val_result.errors:
        print(f"  ERROR [{e.code}] {e.message}")
    for w in val_result.warnings:
        print(f"  WARN  [{w.code}] {w.message}")
    verifier = NousVerifier(program, _verify_pricing(args))  # __s364_p2_cli_direct_v1__
    ver_result = verifier.verify()
    print("")
    print("  \u2550\u2550\u2550 NOUS Consciousness Analysis \u2550\u2550\u2550")
    print("")
    con_souls = [s for s in program.souls if s.consciousness is not None]
    if not con_souls:
        print("  No souls with consciousness found.")
        return
    for soul in con_souls:
        cn = soul.consciousness
        print(f"  \u2500\u2500 {soul.name} \u2500\u2500")
        print(f"  Goals:          {', '.join(cn.goals)}")
        print(f"  Reflect every:  {cn.reflect_every} cycles")
        print(f"  Self-model:     {cn.self_model}")
        print(f"  Goal threshold: {cn.goal_threshold}")
        print(f"  Depth:          {cn.introspection_depth}")
        print("")
    cn_proofs = [p for p in ver_result.proven if "VCS" in str(getattr(p, 'code', ''))]
    cn_warns = [w for w in ver_result.warnings if "VCS" in str(getattr(w, 'code', ''))]
    for p in cn_proofs:
        print(f"  \u2713 [{p.code}] {p.message}")
    for w in cn_warns:
        print(f"  \u26a0 [{w.code}] {w.message}")
    print("")
    print("  \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")

def cmd_metabolism(args: Any) -> None:
    """Show metabolism/energy analysis for a .nous program."""
    from parser import parse_nous
    from validator import NousValidator
    from verifier import NousVerifier
    source = Path(args.file).read_text()
    program = parse_nous(source)
    validator = NousValidator(program)
    val_result = validator.validate()
    for e in val_result.errors:
        print(f"  ERROR [{e.code}] {e.message}")
    for w in val_result.warnings:
        print(f"  WARN  [{w.code}] {w.message}")
    verifier = NousVerifier(program, _verify_pricing(args))  # __s364_p2_cli_direct_v1__
    ver_result = verifier.verify()
    print("")
    print("  \u2550\u2550\u2550 NOUS Metabolism Analysis \u2550\u2550\u2550")
    print("")
    metab_souls = [s for s in program.souls if s.metabolism is not None]
    if not metab_souls:
        print("  No souls with metabolism found.")
        return
    for soul in metab_souls:
        mb = soul.metabolism
        cycles = mb.max_energy / mb.energy_per_cycle if mb.energy_per_cycle > 0 else 0
        print(f"  \u2500\u2500 {soul.name} \u2500\u2500")
        print(f"  Max energy:       {mb.max_energy}")
        print(f"  Drain per cycle:  {mb.energy_per_cycle}")
        print(f"  Recovery rate:    {mb.recovery_rate}/s")
        print(f"  Cycles to empty:  {cycles:.0f}")
        print(f"  Hibernate below:  {mb.hibernate_threshold}")
        if mb.fatigue_tier:
            print(f"  Fatigue tier:     {mb.fatigue_tier}")
        print("")
    mb_proofs = [p for p in ver_result.proven if "VMB" in str(getattr(p, 'code', ''))]
    mb_warns = [w for w in ver_result.warnings if "VMB" in str(getattr(w, 'code', ''))]
    for p in mb_proofs:
        print(f"  \u2713 [{p.code}] {p.message}")
    for w in mb_warns:
        print(f"  \u26a0 [{w.code}] {w.message}")
    print("")
    print("  \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")

def cmd_symbiosis(args: Any) -> None:
    """Show symbiosis bonds and shared memory analysis."""
    from parser import parse_nous
    from validator import NousValidator
    from verifier import NousVerifier

    source = Path(args.file).read_text()
    program = parse_nous(source)

    validator = NousValidator(program)
    val_result = validator.validate()
    for e in val_result.errors:
        print(f"  ERROR [{e.code}] {e.message}")
    for w in val_result.warnings:
        print(f"  WARN  [{w.code}] {w.message}")

    verifier = NousVerifier(program, _verify_pricing(args))  # __s364_p2_cli_direct_v1__
    ver_result = verifier.verify()

    print("")
    print("  ═══ NOUS Symbiosis Analysis ═══")
    print("")

    sym_souls = [s for s in program.souls if s.symbiosis is not None]
    if not sym_souls:
        print("  No souls with symbiosis found.")
        return

    for soul in sym_souls:
        sym = soul.symbiosis
        print(f"  ── {soul.name} ──")
        print(f"  Bonds:            {', '.join(sym.bond_with)}")
        print(f"  Shared memory:    {', '.join(sym.shared_memory) if sym.shared_memory else '—'}")
        print(f"  Sync interval:    {sym.sync_interval}")
        print(f"  Evolve together:  {sym.evolve_together}")
        print("")

    sy_proofs = [p for p in ver_result.proven if "VSY" in str(getattr(p, 'code', ''))]
    sy_warns = [w for w in ver_result.warnings if "VSY" in str(getattr(w, 'code', ''))]
    for p in sy_proofs:
        print(f"  \u2713 [{p.code}] {p.message}")
    for w in sy_warns:
        print(f"  \u26a0 [{w.code}] {w.message}")

    print("")
    print("  \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")

def cmd_telemetry(args: Any) -> None:
    """Show telemetry configuration for a .nous program."""
    from parser import parse_nous
    from validator import NousValidator
    from verifier import NousVerifier

    source = Path(args.file).read_text()
    program = parse_nous(source)

    validator = NousValidator(program)
    val_result = validator.validate()
    for e in val_result.errors:
        print(f"  ERROR [{e.code}] {e.message}")
    for w in val_result.warnings:
        print(f"  WARN  [{w.code}] {w.message}")

    verifier = NousVerifier(program, _verify_pricing(args))  # __s364_p2_cli_direct_v1__
    ver_result = verifier.verify()

    print("")
    print("  ═══ NOUS Telemetry Analysis ═══")
    print("")

    if not program.world or not program.world.telemetry:
        print("  No telemetry block found in world declaration.")
        print("  Add: telemetry { enabled: true exporter: console }")
        return

    t = program.world.telemetry
    print(f"  Enabled:        {t.enabled}")
    print(f"  Exporter:       {t.exporter}")
    if t.endpoint:
        print(f"  Endpoint:       {t.endpoint}")
    print(f"  Sample rate:    {t.sample_rate}")
    print(f"  Trace senses:   {t.trace_senses}")
    print(f"  Trace LLM:      {t.trace_llm}")
    print(f"  Buffer size:    {t.buffer_size}")
    print("")

    soul_count = len(program.souls)
    print(f"  Souls monitored: {soul_count}")
    for soul in program.souls:
        subsystems = []
        if soul.mitosis:
            subsystems.append("mitosis")
        if soul.immune_system:
            subsystems.append("immune")
        if soul.dream_system:
            subsystems.append("dream")
        sub_str = ", ".join(subsystems) if subsystems else "—"
        print(f"    {soul.name}: {sub_str}")
    print("")

    tl_proofs = [p for p in ver_result.proven if "VTL" in str(getattr(p, 'code', ''))]
    tl_warns = [w for w in ver_result.warnings if "VTL" in str(getattr(w, 'code', ''))]
    for p in tl_proofs:
        print(f"  ✓ [{p.code}] {p.message}")
    for w in tl_warns:
        print(f"  ⚠ [{w.code}] {w.message}")

    print("")
    print("  ══════════════════════════════════════")

def cmd_retire(args: Any) -> None:
    """Show clone retirement analysis for a .nous program."""
    from parser import parse_nous
    from validator import NousValidator
    from verifier import NousVerifier

    source = Path(args.file).read_text()
    pass
    program = parse_nous(source)

    validator = NousValidator(program)
    val_result = validator.validate()
    for e in val_result.errors:
        print(f"  ERROR [{e.code}] {e.message}")
    for w in val_result.warnings:
        print(f"  WARN  [{w.code}] {w.message}")

    verifier = NousVerifier(program, _verify_pricing(args))  # __s364_p2_cli_direct_v1__
    ver_result = verifier.verify()

    print("")
    print("  ═══ NOUS Clone Retirement Analysis ═══")
    print("")

    mitosis_souls = [s for s in program.souls if s.mitosis is not None]
    if not mitosis_souls:
        print("  No souls with mitosis found.")
        return

    for soul in mitosis_souls:
        m = soul.mitosis
        has_retire = m.retire_trigger is not None
        print(f"  ── {soul.name} ──")
        print(f"  Max clones:       {m.max_clones}")
        print(f"  Min clones:       {m.min_clones}")
        print(f"  Spawn cooldown:   {m.cooldown}")
        print(f"  Retirement:       {'ENABLED' if has_retire else 'DISABLED — clones never die'}")
        if has_retire:
            print(f"  Retire cooldown:  {m.retire_cooldown}")
            print(f"  Retire window:    {m.max_clones - m.min_clones} clones can be retired")
        print("")

    retire_proofs = [p for p in ver_result.proven if "VRT" in str(getattr(p, 'code', ''))]
    retire_warns = [w for w in ver_result.warnings if "VRT" in str(getattr(w, 'code', ''))]
    for p in retire_proofs:
        print(f"  ✓ [{p.code}] {p.message}")
    for w in retire_warns:
        print(f"  ⚠ [{w.code}] {w.message}")

    print("")
    print("  ══════════════════════════════════════")

def cmd_mitosis(args: argparse.Namespace) -> int:
    """Mitosis analysis — show self-replication config and verification."""
    source = Path(args.file)
    if not source.exists():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 1
    program, _, _, result = _parse_and_validate(source)
    if program is None:
        return result

    mitosis_souls = [s for s in program.souls if s.mitosis is not None]
    if not mitosis_souls:
        print("No souls with mitosis blocks found.")
        return 0

    world_name = program.world.name if program.world else "Unknown"
    print(f"\n  ═══ NOUS Mitosis Analysis — {world_name} ═══")
    print()

    from verifier import verify_program, TIER_COSTS
    vresult = verify_program(program, _verify_pricing(args))  # __s364_p2_cli_mitosis_v1__

    for soul in mitosis_souls:
        m = soul.mitosis
        tier = soul.mind.tier.value if soul.mind else "Tier1"
        clone_tier = m.clone_tier or tier
        print(f"  ── {soul.name} ──")
        print(f"  Parent tier:     {tier}")
        print(f"  Clone tier:      {clone_tier}")
        print(f"  Max clones:      {m.max_clones}")
        print(f"  Cooldown:        {m.cooldown}")
        print(f"  Verify clones:   {m.verify}")
        print(f"  Trigger:         {m.trigger}")
        print()

    # Print mitosis-specific verification results
    mitosis_items = [i for i in vresult.items if i.category == "mitosis"]
    if mitosis_items:
        print("  ── Verification ──")
        for item in mitosis_items:
            icon = {"ERROR": "✗", "WARNING": "⚠", "INFO": "ℹ", "PROVEN": "✓"}.get(item.severity, "?")
            print(f"  {icon} [{item.code}] {item.message}")
        print()

    verified = len([i for i in mitosis_items if i.severity == "PROVEN"])
    errors = len([i for i in mitosis_items if i.severity == "ERROR"])
    warnings = len([i for i in mitosis_items if i.severity == "WARNING"])
    total_clones = sum(s.mitosis.max_clones for s in mitosis_souls)
    print(f"  ══════════════════════════════════════")
    print(f"  {len(mitosis_souls)} soul(s) with mitosis | {total_clones} max clones")
    print(f"  Verification: {verified} verified, {warnings} warnings, {errors} errors")
    return 1 if errors else 0


def cmd_diff(args: argparse.Namespace) -> int:
    """Behavioral diff between two .nous files."""
    from behavioral_diff import diff_files
    output = diff_files(
        args.file,
        args.target,
        output_json=getattr(args, 'json_output', False),
        verdict=getattr(args, 'verdict', False),  # __s171_leg1_cli_diff_verdict_v1__
        threshold_pct=getattr(args, 'threshold_pct', None),
    )
    print(output)
    return 0

def cmd_cost(args: argparse.Namespace) -> int:
    """Cost Oracle — predictive cost analysis."""
    from cost_oracle import oracle_file
    output = oracle_file(args.file, period_days=getattr(args, 'period', 30), output_json=getattr(args, 'json_output', False))
    print(output)
    return 0

# __governance_cli_v1__
class _LedgerSourceError(Exception):  # __s154_u3_ledger_source_v1__
    pass


def _ledger_quorum_map_from_source(
    source_path: str,
    trace_smt_spec_sha256: str,
    prices: str | None,
    margin_pct: int,
) -> dict[str, int]:
    from pathlib import Path
    from parser import parse_nous
    from pricing import load_pricing
    from smt_emit import emit_smt, EmitError
    src = Path(source_path)
    if not src.is_file():
        raise _LedgerSourceError(f"--source file not found: {src}")
    source_text = src.read_text(encoding="utf-8")
    try:
        program = parse_nous(source_text)
    except Exception as exc:
        raise _LedgerSourceError(
            f"--source parse failed: {exc}"
        ) from exc
    custom = Path(prices) if prices else None
    try:
        pricing = load_pricing(custom)
    except Exception as exc:
        raise _LedgerSourceError(
            f"--source pricing load failed: {exc}"
        ) from exc
    try:
        spec = emit_smt(
            program, pricing, source_text=source_text,
            margin_pct=margin_pct,
        )
    except EmitError as exc:
        raise _LedgerSourceError(
            f"--source emit failed: {exc}"
        ) from exc
    derived = spec.sha256()
    if derived != trace_smt_spec_sha256:
        raise _LedgerSourceError(
            "--source smt_spec_sha256 mismatch: source re-derives "
            f"{derived} but trace declares {trace_smt_spec_sha256}; "
            "refusing to attach K from a non-matching spec"
        )
    quorum_map = {action: 1 for action in spec.gated_actions}
    quorum_map.update(dict(spec.gated_quorums))
    return quorum_map


def cmd_governance(args: Any) -> int:
    """Governance inspector: policies, interventions, stats."""
    sub = getattr(args, "gov_action", None)
    if sub == "policies":
        from governance import inspect_policies_cli
        return inspect_policies_cli(args.source)
    elif sub == "inspect":
        from governance import inspect_log_cli
        soul = getattr(args, "soul", None)
        limit = getattr(args, "limit", 50)
        return inspect_log_cli(args.log, soul=soul, limit=limit)
    elif sub == "stats":
        from governance import stats_log_cli
        return stats_log_cli(args.log)
    # __governance_lint_cli_v1__
    # __governance_lint_cli_error_on_cmd_v1__
    elif sub == "lint":
        from governance_lint import lint_cli
        fmt = getattr(args, "format", "text")
        strict = getattr(args, "strict", False)
        error_on = getattr(args, "error_on", None)
        return lint_cli(args.source, output_format=fmt, strict=strict, error_on=error_on)
    # __s152_u2_gov_ledger_dispatch_v1__
    elif sub == "ledger":
        from decision_ledger import (
            build_ledger,
            build_ledger_from_path,
            render_text,
        )
        fmt = getattr(args, "format", "text")
        source = getattr(args, "source", None)
        if source:  # __s154_u3_ledger_source_v1__
            from nous_trace import load_trace
            envelope = load_trace(args.trace)
            try:
                quorum_map = _ledger_quorum_map_from_source(
                    source,
                    envelope.smt_spec_sha256,
                    getattr(args, "prices", None),
                    getattr(args, "margin", 0),
                )
            except _LedgerSourceError as exc:
                print(f"REFUSED: {exc}", file=sys.stderr)
                return 1
            report = build_ledger(envelope, quorum_map)
        else:
            report = build_ledger_from_path(args.trace)
        if fmt == "json":
            print(report.model_dump_json(indent=2))
        else:
            print(render_text(report))
        return 0
    else:
        print("Usage: nous governance {policies|inspect|stats|lint|ledger}")
        return 1


# __templates_cli_v1__
def cmd_templates(args) -> int:
    """Manage shipped .nous templates (list, show, extract)."""
    import templates as _tpl

    action = getattr(args, "tpl_action", None)

    if action == "list":
        names = _tpl.list_templates()
        if not names:
            print("No templates are bundled with this installation.")
            return 0
        print(f"Available templates ({len(names)}):")
        for n in names:
            print(f"  - {n}")
        return 0

    if action == "show":
        name = getattr(args, "name", None)
        if not name:
            print("Usage: nous templates show <name>", file=sys.stderr)
            return 1
        try:
            src = _tpl.get_template_source(name)
        except _tpl.TemplateNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        sys.stdout.write(src)
        if not src.endswith("\n"):
            sys.stdout.write("\n")
        return 0

    if action == "extract":
        name = getattr(args, "name", None)
        dest = getattr(args, "dest", ".")
        overwrite = getattr(args, "overwrite", False)
        if not name:
            print("Usage: nous templates extract <name> [--dest DIR] [--overwrite]",
                  file=sys.stderr)
            return 1
        try:
            out_path = _tpl.extract_template(name, dest_dir=dest, overwrite=overwrite)
        except _tpl.TemplateNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        except _tpl.TemplateExtractError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        print(f"Extracted: {out_path}")
        return 0

    print("Usage: nous templates {list|show|extract}", file=sys.stderr)
    return 1



def cmd_memory(args: argparse.Namespace) -> int:  # __s106_cmd_memory_v1__
    from pathlib import Path
    import memory_keyring as _kr
    import memory_store as _st
    import memory_index as _ix

    action = getattr(args, "mem_action", None)

    def _require_hex64(label: str, value: str) -> bool:
        if not isinstance(value, str) or len(value) != 64:
            print(f"Error: {label} must be 64 hex chars", file=sys.stderr)
            return False
        return True

    if action == "init":
        world = getattr(args, "world")
        base_dir = Path(getattr(args, "base_dir"))
        if not _require_hex64("world", world):
            return 1
        if _kr.is_initialized(world, base_dir):
            print(f"Already initialized: world {world}")
            return 0
        try:
            pub_b64, kid = _kr.init_world_memory(world, base_dir)
        except _kr.MemoryKeyringError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Initialized world {world}")
        print(f"  public_key_b64: {pub_b64}")
        print(f"  key_id: {kid}")
        return 0

    if action == "append":
        world = getattr(args, "world")
        soul = getattr(args, "soul")
        base_dir = Path(getattr(args, "base_dir"))
        for label, value in (
            ("world", world),
            ("soul", soul),
            ("source-sha", getattr(args, "source_sha")),
            ("manifest-sha", getattr(args, "manifest_sha")),
            ("event-hash", getattr(args, "event_hash")),
        ):
            if not _require_hex64(label, value):
                return 1
        timestamp = getattr(args, "timestamp", None)
        if not timestamp:
            from datetime import datetime, timezone
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            entry = _st.append_entry(
                world_sha256=world,
                producing_soul_sha256=soul,
                source_sha256=getattr(args, "source_sha"),
                run_manifest_sha256=getattr(args, "manifest_sha"),
                event_hash=getattr(args, "event_hash"),
                outcome=getattr(args, "outcome"),
                trigger_kind=getattr(args, "trigger_kind"),
                cost=getattr(args, "cost"),
                timestamp=timestamp,
                base_dir=base_dir,
            )
        except (_kr.MemoryKeyringError, _st.MemoryStoreError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Appended seq {entry.seq} to world {world} soul {soul}")
        return 0

    if action == "verify":
        world = getattr(args, "world")
        soul = getattr(args, "soul", None)
        base_dir = Path(getattr(args, "base_dir"))
        if not _require_hex64("world", world):
            return 1
        if soul is not None and not _require_hex64("soul", soul):
            return 1
        souls = [soul] if soul is not None else _st.list_soul_chains(world, base_dir)
        if not souls:
            print(f"No chains found for world {world}")
            return 0
        try:
            for s in souls:
                chain = _st.read_chain(world, s, base_dir)
                head = _st.chain_head(world, s, base_dir)
                print(f"OK soul {s}: {len(chain)} entries, head {head}")
        except _st.MemoryStoreError as exc:
            print(f"Integrity break: {exc}", file=sys.stderr)
            return 2
        snapshot = _st.memory_snapshot(world, base_dir)
        print(f"snapshot {snapshot}")
        return 0

    if action == "reindex":
        base_dir = Path(getattr(args, "base_dir"))
        db = getattr(args, "db", None)
        db_path = Path(db) if db else _ix.default_index_path()
        try:
            count = _ix.build_index(base_dir, db_path)
            result = _ix.verify_index(base_dir, db_path)
        except _ix.MemoryIndexError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Indexed {count} entries into {db_path}")
        print(f"verify: {result.model_dump()}")
        return 0

    print("Usage: nous memory {init|append|verify|reindex}", file=sys.stderr)
    return 1


def build_parser() -> "argparse.ArgumentParser":  # __s104_build_parser_v1__
    ap = argparse.ArgumentParser(prog="nous", description="NOUS — The Living Language v2.0")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("compile", help="Compile .nous to Python")
    p.add_argument("file"); p.add_argument("-o", "--output")
    p.add_argument("--node", default=None, help="Node filter for distributed compilation")
    p.add_argument("--target", default="python", choices=["python", "js", "wasm"], help="Compilation target")

    p = sub.add_parser("run", help="Compile and execute")
    p.add_argument("file"); p.add_argument("--keep", action="store_true")
    p.add_argument("--node", default=None, help="Node name for distributed execution")
    p.add_argument("--mode", default="dry-run", choices=["dry-run", "live"], help="Runtime mode")
    p.add_argument("--cycles", type=int, default=3, help="Max cycles")
    p.add_argument("--budget", type=float, default=0.33, help="Daily budget USD")

    p.add_argument("--hot", action="store_true", help="Enable hot reload — swap souls on save")
    p.add_argument("--emit-trace", action="store_true", help="Emit a signed runtime conformance trace (trace_<world>_<mode>.json)")  # __nous_n2b_cli_arg_v1__
    p.add_argument("--consult-memory", action="store_true", help="Consult persistent memory for the producing soul and record it in the signed trace (requires --emit-trace; Phase 1: single-soul worlds only)")  # __s107_u5_cli_arg_v1__
    p.add_argument("--apply-remedy", action="store_true", help="Commit to the promoted remedy from memory and record it in the signed trace (requires --consult-memory; Phase 2.0: at most one promotion)")  # __s111_u6_cli_arg_v1__
    p = sub.add_parser("validate", help="Validate .nous file")
    p.add_argument("file")

    p = sub.add_parser("typecheck", help="Type check .nous file")
    p.add_argument("file")

    p = sub.add_parser("docker", help="Generate Docker deployment")
    p.add_argument("file")
    p.add_argument("--tag", default=None, help="Docker image tag")
    p.add_argument("--port", type=int, default=8080, help="Health check port")

    p = sub.add_parser("debug", help="Interactive debugger")
    p.add_argument("file")

    p = sub.add_parser("shell", help="Interactive REPL v3")
    p.add_argument("file", nargs="?", default=None, help=".nous file to load")

    p = sub.add_parser("test", help="Run test blocks")
    p.add_argument("file")

    p = sub.add_parser("watch", help="Watch mode — auto-recompile on save")
    p.add_argument("file")
    p.add_argument("-o", "--output", default=None)
    p.add_argument("--interval", type=float, default=1.0)

    p = sub.add_parser("profile", help="Per-soul cost and performance analysis")
    p.add_argument("file")

    p = sub.add_parser("plugins", help="Plugin manager")
    p.add_argument("subcmd", choices=["list", "check"], help="Subcommand")
    p.add_argument("file", nargs="?", default=None, help=".nous file for check")

    p = sub.add_parser("pkg", help="Package manager")
    p.add_argument("subcmd", choices=["install", "list", "init", "uninstall", "publish", "registry"], help="Subcommand")
    p.add_argument("target", nargs="?", default=None, help="Package path or name")

    p = sub.add_parser("ast", help="Print Living AST")
    p.add_argument("file"); p.add_argument("--json", action="store_true")

    p = sub.add_parser("evolve", help="Run evolution cycles")
    p.add_argument("file"); p.add_argument("--cycles", type=int, default=3)
    p.add_argument("--save", action="store_true")

    p = sub.add_parser("nsp", help="Parse/compress NSP tokens")
    p.add_argument("text"); p.add_argument("--compress", action="store_true")

    p = sub.add_parser("info", help="Show program summary")
    p.add_argument("file")

    p = sub.add_parser("bridge", help="Analyze Noosphere integration")
    p.add_argument("file")

    p = sub.add_parser("crossworld", help="Cross-world type check")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("bench", help="Run benchmarks")
    p.add_argument("file"); p.add_argument("--save-baseline", action="store_true")
    p.add_argument("--json", action="store_true"); p.add_argument("--runs", type=int, default=50)
    p = sub.add_parser("docs", help="Generate HTML documentation")
    p.add_argument("file"); p.add_argument("-o", "--output", help="Output path")
    p = sub.add_parser("fmt", help="Format .nous file")
    p.add_argument("file"); p.add_argument("-w", "--write", action="store_true", help="Write in-place")
    p.add_argument("--check", action="store_true", help="Check only, exit 1 if would change")

    p = sub.add_parser("noesis", help="Noesis intelligence engine")
    noesis_sub = p.add_subparsers(dest="noesis_command", required=True)
    noesis_sub.add_parser("stats", help="Lattice statistics")
    ns_p = noesis_sub.add_parser("gaps", help="Knowledge gaps")
    ns_p.add_argument("--limit", type=int, default=10)
    noesis_sub.add_parser("topics", help="Topic discovery")
    ns_p = noesis_sub.add_parser("evolve", help="Run evolution cycle")
    ns_p.add_argument("--save", action="store_true")
    ns_p = noesis_sub.add_parser("search", help="Search lattice")
    ns_p.add_argument("query"); ns_p.add_argument("--top-k", type=int, default=5)
    ns_p = noesis_sub.add_parser("think", help="Think with oracle fallback")
    ns_p.add_argument("query")
    noesis_sub.add_parser("feeds", help="Suggest feeds")
    noesis_sub.add_parser("weaning", help="Oracle weaning status")
    ns_p = noesis_sub.add_parser("export", help="Export lattice summary")
    ns_p.add_argument("--json", dest="json_export", action="store_true")

    p = sub.add_parser("build", help="Build entire workspace from nous.toml")

    p = sub.add_parser("init", help="Initialize nous.toml in current directory")
    p.add_argument("directory", nargs="?", default=None, help="Target directory")
    p.add_argument("--name", default=None, help="Project name")
    p.add_argument("--entry", default=None, help="Entry .nous file")

    p = sub.add_parser("migrate", help="Migrate Python/YAML agents to .nous")
    p.add_argument("file", help="Python file, YAML file, or directory")
    p.add_argument("-o", "--output", default=None, help="Output .nous path")

    p = sub.add_parser("viz", help="Visualize nervous system as HTML graph")
    p.add_argument("file", nargs="?", default=None, help=".nous file (or omit for workspace)")
    p.add_argument("-o", "--output", default=None, help="Output HTML path")

    p = sub.add_parser("lsp", help="Language Server Protocol / code check")
    p.add_argument("subcmd", nargs="?", default=None, choices=["check"], help="Subcommand")
    p.add_argument("target", nargs="?", default=None, help=".nous file for check mode")

    p = sub.add_parser("create", help="Generate .nous from natural language description")
    p.add_argument("description", help="Natural language description of the agent system")
    p.add_argument("-o", "--output", default=None, help="Output .nous file path")
    p.add_argument("--template-only", action="store_true", help="Use template engine only (no LLM)")

    p = sub.add_parser("verify", help="Formal verification of .nous program")
    p.add_argument("file")
    # __governance_lint_verify_subparser_v1__
    p.add_argument("--no-lint", action="store_true", help="Skip governance lint after verification")
    p.add_argument("--lint-strict", action="store_true", help="Lint: fail on warnings too")
    p.add_argument("--lint-error-on", default=None, metavar="CODES", help="Lint: elevate rules (e.g. L010,L007)")
    # __cost_cap_phase4_smt_options_v1__
    p.add_argument("--smt", action="store_true", help="Run SMT cost_cap proof (Phase 4)")
    p.add_argument("--prices", metavar="PATH", help="Override pricing TOML path (default: layered lookup)")  # __s364_p2_cli_prices_help_v1__
    p.add_argument("--timeout-ms", type=int, default=30000, help="Z3 timeout in ms (--smt only)")
    p.add_argument("--no-manifest", action="store_true", help="Skip signed manifest (--smt only)")
    p.add_argument("--manifest-out", metavar="PATH", help="Manifest output path (--smt only)")
    p.add_argument("--key-path", metavar="PATH", help="ed25519 signing key path (--smt only)")
    p.add_argument("--smt-margin", type=int, default=0, metavar="PCT", help="Conservative safety margin 0..99 (--smt only); proves total_cost stays under (cap * (100-PCT)/100)")
    p.add_argument("--coverage-threshold", metavar="EXPR", default=None, help="Also prove policy coverage over this NOUS threshold expression (--smt only); binds coverage sha into the manifest, REFUTED fails closed")  # __s115_coverage_threshold_arg_v1__
    p.add_argument("--supersedes", metavar="PATH", default=None, help="Predecessor signed manifest this run supersedes (envelope-binding; --smt only). Verifies the predecessor Ed25519 signature and binds its canonical-body sha256 as prior_digest. REFUSED on invalid predecessor signature or no-op re-binding. The offline verifier is the actual guard; this is admission control.")  # __s119_supersedes_flag_v1__
    p.add_argument("--chain-coverage", metavar="MODE", default=None, choices=["full"], help="Chain coverage mode (--smt --supersedes only). 'full' carries per-link source.nous and re-derives each prior link's blocking net from its carried source, proving net containment across every hop (prior-link coverage completeness remains signature-attested); requires --supersedes. Omitted: threshold-only chain (byte-identical to prior behavior).")  # __s127_chain_coverage_flag_v1__  # __s128_chain_help_honesty_v1__
    p.add_argument("--materiality-against", metavar="PATH", default=None, dest="materiality_against", help="Classify this build's change vs a PRIOR .nous source (behavioral diff -> minor/material) and emit a sha-pinned materiality.json carried in the dossier. Classification, not an Article 25 proof; orthogonal to --supersedes (which binds the proof leg). Refused with --gap-witness. Omitted: no classification emitted (byte-identical).")  # __s171_materiality_arg_v1__
    p.add_argument("--materiality-threshold-pct", dest="materiality_threshold_pct", type=float, default=10.0, help="Absolute total cost delta percent at or above which --materiality-against classifies the change as material (default 10.0).")  # __s171_materiality_arg_v1__
    p.add_argument("--pce", metavar="PATH", default=None, dest="pce", help="Bind a predetermined-change envelope (EU AI Act Article 43(4) / Annex IV 2(f)) into the signed manifest. Validates well-formedness (envelope.parse_envelope), sha-pins it as pce_sha256, and writes pce.json next to the manifest; build_dossier carries it and the offline verifier evidences cumulative membership (WITHIN/OUTSIDE, monitor not gate). Requires --pce-baseline. Refused with --gap-witness. Omitted: byte-identical.")  # __s190_pce_arg_v1__
    p.add_argument("--pce-baseline", metavar="PATH", default=None, dest="pce_baseline", help="Committed baseline obligations canon the --pce envelope binds to; its sha256 must equal the envelope baseline_canon_sha256. Written as baseline.canon next to the manifest.")  # __s190_pce_arg_v1__
    p.add_argument("--pce-anchor", metavar="PATH", default=None, dest="pce_anchor", help="Bind a pre-commitment receipt (pce.anchor.json from 'nous pce-anchor') for the --pce envelope into the signed manifest as pce_anchor_sha256 and carry it as a dossier sidecar. The receipt anchored_pce_sha256 must equal the bound envelope sha256. Evidences pre-commitment-in-time; ordering vs a later change is the verifier's relational computation. Requires --pce. Omitted: byte-identical.")  # __s191_pce_anchor_arg_v1__
    p.add_argument("--witness", metavar="PATH", default=None, dest="witness", help="Bind a witnessed envelope-checkpoint sidecar (envelope.witness.json from the witness cosignature ceremony) into the signed manifest as envelope_witness_sha256 and carry it as a dossier sidecar. The offline verifier re-derives env_root from the enumerated fan and evidences k-of-n witness non-equivocation (MET/UNDER-QUORUM, monitor not gate); independence is a named trust assumption, auditor-pinned via witness_keys.json or NOUS_WITNESS_KEYS else operator-supplied (downgrade). Independent of --pce. Omitted: byte-identical.")  # __s194_envelope_witness_arg_v1__
    # __session64_publish_removal_v1__
    # __session64_smt_margin_v1__

    p = sub.add_parser("pce-anchor", help="Pre-commit a predetermined-change envelope (pce.json) in time: Rekor v2 + RFC 3161 over the envelope bytes (EU AI Act Article 43(4) / Annex IV 2(f)). Standalone assessment-time ceremony; evidences pre-commitment-in-time, not envelope adequacy, not ordering, not a legal determination. LIVE network ceremony.")  # __s191_pce_anchor_subparser_v1__
    p.add_argument("envelope", metavar="PCE_JSON", help="Predetermined-change envelope (pce.json) to anchor")  # __s191_pce_anchor_subparser_v1__
    p.add_argument("--out", metavar="PATH", default=None, dest="out", help="Receipt output path (default: pce.anchor.json next to the envelope)")  # __s191_pce_anchor_subparser_v1__

    p = sub.add_parser("build-witness", help="Assemble a witnessed envelope-checkpoint sidecar (envelope.witness.json) from COLLECTED 0x04 cosignature lines and operator-pinned expected witnesses (--assemble-only). COMPOSE-ONLY, DARK. The producer holds only the log key; it NEVER holds or generates witness keys and NEVER self-cosigns (operator-minted witnesses void non-equivocation). Each collected line is verified-before-include against exactly one pinned (name, key); an unpinned line is REFUSED with zero writes. The fan is derived SOLELY from the operator store (single source; fan order == leaf order == checkpoint order) and must re-derive the checkpoint head or assembly REFUSES. Operator pinning here is a COLLECTION-TIME integrity check; it does NOT establish independence -- the auditor's witness_keys.json / NOUS_WITNESS_KEYS pin stays authoritative and the verifier's operator-supplied downgrade is unchanged. Split-view is refused at WITNESS time; the offline verifier does not re-check consistency, by shipped design. EVIDENCES k-of-n non-equivocation; monitor not gate; proves nothing.")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--checkpoint-note", metavar="PATH", required=True, dest="checkpoint_note", help="Path to the log-signed envelope checkpoint note (the 'envelope_note' from build_envelope_checkpoint) the witnesses cosigned.")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--pins", metavar="PATH", required=True, dest="pins", help="JSON list of operator-pinned expected witnesses [{name, pubkey_b64}, ...] (32-byte Ed25519 raw pubkeys, base64). Verify-before-include pins; also carried as the verifier's operator-supplied downgrade fallback.")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--cosig-lines", metavar="PATH", required=True, dest="cosig_lines", help="Path to collected cosignature lines, one C2SP 0x04 note signature line per row, gathered out-of-band from INDEPENDENT witnesses.")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--threshold", metavar="K", type=int, required=True, dest="threshold", help="k-of-n quorum threshold (positive int, <= number of pinned witnesses).")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--from-store", action="store_true", dest="from_store", help="Derive the fan from the operator append-only store (the ONLY fan source). Required; explicit-JSON fan is deferred to the live-POST increment.")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--store-path", metavar="PATH", default=None, dest="store_path", help="Override the envelope store path (default: envelope_ledger.default_store_path()).")  # __s196_incd_build_witness_subparser_v1__
    p.add_argument("--out", metavar="PATH", default=None, dest="witness_out", help="Sidecar output path (default: envelope.witness.json in the current directory).")  # __s196_incd_build_witness_subparser_v1__

    p = sub.add_parser("emit-request", help="Emit the C2SP tlog-witness add-checkpoint request body for the current envelope checkpoint to a file (the emit half of --assemble-only). PURE: reads the operator append-only store, load-or-creates the persistent XDG envelope-log key, builds the log-signed checkpoint, and writes ONLY the request body -- NO network call (the operator POSTs it out-of-band to the witness add-checkpoint endpoint, exactly as build-witness collects cosignature lines out-of-band). Feed the returned 0x04 cosignature line(s) to build-witness --assemble-only. DARK. EMITS a request; evidences nothing by itself; monitor not gate; proves nothing.")  # __s200_emit_request_subparser_v1__
    p.add_argument("--prev-size", metavar="N", type=int, required=True, dest="prev_size", help="The witness's last-cosigned tree size for this origin (0 at genesis / first submission to a witness that has never seen this log). The emitted body carries an RFC 6962 consistency proof from N to the current size (empty iff N==0).")  # __s200_emit_request_subparser_v1__
    p.add_argument("--store-path", metavar="PATH", default=None, dest="store_path", help="Override the envelope store path (default: envelope_ledger.default_store_path()).")  # __s200_emit_request_subparser_v1__
    p.add_argument("--log-key-path", metavar="PATH", default=None, dest="log_key_path", help="Persistent envelope-log Ed25519 key path (default: ~/.local/share/nous/keys/envelope-log.key; load-or-created, PKCS8 PEM, 0600). This is the production log identity that registers with the witness network.")  # __s200_emit_request_subparser_v1__
    p.add_argument("--out", metavar="PATH", default=None, dest="out", help="Request body output path (default: envelope.add-checkpoint.req in the current directory).")  # __s200_emit_request_subparser_v1__


    p = sub.add_parser("self-compile", help="Self-hosting: compile .nous via compiler.nous")
    p.add_argument("files", nargs="+", help=".nous files to compile")
    p.add_argument("--target", default="python", choices=["python", "js"])
    p.add_argument("-o", "--output", default=None, help="Output directory")

    p = sub.add_parser("wasm", help="Build browser-ready WASM/JS bundle")
    p.add_argument("file", help=".nous source file")
    p.add_argument("-o", "--output", default=None, help="Output path")
    p.add_argument("--target", default="html", choices=["html", "js", "mjs"], help="Output format")

    p = sub.add_parser("cost", help="Cost Oracle - predictive cost analysis")
    p.add_argument("file", help=".nous file to analyze")
    p.add_argument("--period", type=int, default=30, help="Projection period in days")
    p.add_argument("--json-output", action="store_true", dest="json_output", help="JSON output")

    sub.add_parser("version", help="Show version")

    # __cost_cap_phase3b_cli_hook_v1__
    build_prices_parser(sub)
    build_dossier_parser(sub)
    # __session64_dossier_v1__
    build_dossier_spec_parser(sub)  # __session77_cli_dossier_spec_wiring_v1__
    build_conformance_parser(sub)  # __session96_cli_conformance_hook_v1__
    build_vsa_parser(sub)  # __s157_u3_cli_vsa_hook_v1__
    build_continuity_parser(sub)  # __s177_p1_cli_continuity_hook_v1__
    build_verify_release_parser(sub)  # __s167_p2_cli_verify_release_hook_v1__
    build_ndec_parser(sub)  # __s147_u3b_ndec_parser_hook_v1__
    build_verify_sequence_parser(sub)  # __phase2_stage6_cli_wiring_v1__
    build_verify_coverage_parser(sub)  # __s114_coverage_cli_v1__
    build_verify_cost_parser(sub)  # __s170_leg6b_verify_cost_v1__
    build_skill_export_parser(sub)  # __session77_cli_skill_export_wiring_v1__
    # __cost_cap_phase3c_cli_hook_v1__
    build_emit_smt_parser(sub)
    # __cost_cap_phase4_cli_hook_v1__
    # (SMT options are added to the existing 'verify' subparser below)

    p = sub.add_parser("dream", help="Dream system analysis")
    p.add_argument("file", help=".nous file to analyze")

    p = sub.add_parser("immune", help="Immune system analysis")
    p.add_argument("file", help=".nous file to analyze")

    p = sub.add_parser("mitosis", help="Mitosis analysis — self-replication config")
    p.add_argument("file", help=".nous file to analyze")

    p = sub.add_parser("consciousness", help="Consciousness/self-reflection analysis")
    p.add_argument("file", help=".nous file to analyze")
    p = sub.add_parser("metabolism", help="Metabolism/energy analysis")
    p.add_argument("file", help=".nous file to analyze")
    p = sub.add_parser("symbiosis", help="Symbiosis bond analysis")
    p.add_argument("file", help=".nous file to analyze")
    p = sub.add_parser("telemetry", help="Telemetry configuration analysis")
    p.add_argument("file", help=".nous file to analyze")
    p = sub.add_parser("retire", help="Clone retirement analysis")
    p.add_argument("file", help=".nous file to analyze")
    p = sub.add_parser("diff", help="Behavioral diff between two .nous files")

    p.add_argument("file", help="Original .nous file")
    p.add_argument("target", help="Modified .nous file")
    p.add_argument("--json", dest="json_output", action="store_true", help="Output as JSON")
    p.add_argument("--verdict", action="store_true", help="Append a materiality classification (minor vs material) advising the governance route; classification, not an Article 25 proof. Default output is unchanged without this flag.")  # __s171_leg1_diff_verdict_args_v1__
    p.add_argument("--threshold-pct", dest="threshold_pct", type=float, default=10.0, help="Absolute total cost delta percent at or above which --verdict classifies a change as material (default 10.0).")  # __s171_leg1_diff_verdict_args_v1__

    # __cli_replay_register_v1__
    p = sub.add_parser(
        "replay",
        help="Inspect/verify/diff/mutate a deterministic replay event log",
    )
    p.add_argument("log", help="Path to baseline event log (.jsonl)")
    p.add_argument("--verify", action="store_true",
                   help="Verify hash chain only (exit 2 if broken)")
    p.add_argument("--diff", metavar="LOG2", default=None,
                   help="Compare against a second event log structurally")
    p.add_argument("--mutate", metavar="SRC_NOUS", default=None,
                   help="Re-run modified .nous source against baseline log")
    p.add_argument("--deep", action="store_true",
                   help="For --diff: also compare event data payloads")
    p.add_argument("--json", action="store_true",
                   help="Emit machine-parseable JSON instead of text")
    # __cli_replay_risk_flags_v1__
    p.add_argument("--risk-report", action="store_true", dest="risk_report",
                   help="Run RiskEngine on the log and print a risk report (exit 5 if any rule triggered)")
    p.add_argument("--rules", metavar="YAML", default=None,
                   help="Custom risk rules YAML file (default: risk_rules.yaml in install dir)")
    p.add_argument("--verbose", action="store_true",
                   help="For --risk-report: include per-event triggered rows")


    # __governance_cli_v1__ subparser
    p_gov = sub.add_parser(
        "governance",
        help="Governance inspector: policies, interventions, stats",
    )
    gov_sub = p_gov.add_subparsers(dest="gov_action")
    p_gov_pol = gov_sub.add_parser("policies", help="List policies in a .nous file")
    p_gov_pol.add_argument("source", help="Path to .nous file")
    p_gov_insp = gov_sub.add_parser("inspect", help="Show intervention events from a log")
    p_gov_insp.add_argument("log", help="Path to JSONL event log")
    p_gov_insp.add_argument("--soul", default=None, help="Filter by soul name")
    p_gov_insp.add_argument("--limit", type=int, default=50, help="Max events to show")
    p_gov_stats = gov_sub.add_parser("stats", help="Aggregated governance stats from a log")
    p_gov_stats.add_argument("log", help="Path to JSONL event log")
    # __governance_lint_subparser_v1__
    p_gov_lint = gov_sub.add_parser("lint", help="Static analysis for policies in a .nous file")
    p_gov_lint.add_argument("source", help="Path to .nous file")
    p_gov_lint.add_argument("--format", default="text", choices=["text", "json"], help="Output format")
    p_gov_lint.add_argument("--strict", action="store_true", help="Exit 1 on warnings too")
    # __governance_lint_error_on_arg_v1__
    p_gov_lint.add_argument(
        "--error-on",
        default=None,
        metavar="CODES",
        help="Comma-separated rule codes to elevate to error (e.g. L010,L007)",
    )

    # __s152_u2_gov_ledger_subparser_v1__
    p_gov_ledger = gov_sub.add_parser(
        "ledger",
        help="Decision-ledger view of a signed trace (presentation only)",
    )
    p_gov_ledger.add_argument("trace", help="Path to signed trace JSON")
    p_gov_ledger.add_argument(
        "--format", default="text", choices=["text", "json"],
        help="Output format",
    )
    p_gov_ledger.add_argument(  # __s154_u3_ledger_source_v1__
        "--source", default=None,
        help="Path to the .nous source; re-derives the SMT spec to "
             "attach declared quorum K per gated action. Refuses if the "
             "re-derived smt_spec_sha256 does not match the trace.",
    )
    p_gov_ledger.add_argument(
        "--prices", default=None,
        help="Custom pricing TOML (must match the proof pricing to "
             "reproduce smt_spec_sha256)",
    )
    p_gov_ledger.add_argument(
        "--margin", type=int, default=0,
        help="cost_cap margin pct used in the proof (must match to "
             "reproduce smt_spec_sha256)",
    )

    # __templates_subparser_v1__
    p_tpl = sub.add_parser(
        "templates",
        help="Manage shipped .nous templates",
    )
    tpl_sub = p_tpl.add_subparsers(dest="tpl_action")
    tpl_sub.add_parser("list", help="List available bundled templates")
    p_tpl_show = tpl_sub.add_parser("show", help="Print a template's source to stdout")
    p_tpl_show.add_argument("name", help="Template name (with or without .nous suffix)")
    p_tpl_extract = tpl_sub.add_parser("extract", help="Copy a template to a directory")
    p_tpl_extract.add_argument("name", help="Template name (with or without .nous suffix)")
    p_tpl_extract.add_argument("--dest", default=".", help="Destination directory (default: CWD)")
    p_tpl_extract.add_argument("--overwrite", action="store_true", help="Replace existing file at destination")


    # __s106_memory_subparser_v1__
    p_mem = sub.add_parser(
        "memory",
        help="Persistent per-world soul memory: init, append, verify, reindex",
    )
    mem_sub = p_mem.add_subparsers(dest="mem_action")

    p_mem_init = mem_sub.add_parser("init", help="Initialize per-world memory signing key (explicit ceremony)")
    p_mem_init.add_argument("--world", required=True, help="World SHA-256 (64 hex chars)")
    p_mem_init.add_argument("--base-dir", default="/var/lib/nous", dest="base_dir", help="Memory base directory (default: /var/lib/nous)")

    p_mem_append = mem_sub.add_parser("append", help="Append a signed entry to a soul chain")
    p_mem_append.add_argument("--world", required=True, help="World SHA-256 (64 hex chars)")
    p_mem_append.add_argument("--soul", required=True, help="Producing soul SHA-256 (64 hex chars)")
    p_mem_append.add_argument("--source-sha", required=True, dest="source_sha", help="Source SHA-256 (64 hex chars)")
    p_mem_append.add_argument("--manifest-sha", required=True, dest="manifest_sha", help="Run manifest SHA-256 (64 hex chars)")
    p_mem_append.add_argument("--event-hash", required=True, dest="event_hash", help="Event hash (64 hex chars)")
    p_mem_append.add_argument("--outcome", required=True, help="Outcome label")
    p_mem_append.add_argument("--trigger-kind", required=True, dest="trigger_kind", help="Trigger kind label")
    p_mem_append.add_argument("--cost", required=True, help="Cost (string)")
    p_mem_append.add_argument("--timestamp", default=None, help="ISO-8601 UTC timestamp (default: now)")
    p_mem_append.add_argument("--base-dir", default="/var/lib/nous", dest="base_dir", help="Memory base directory (default: /var/lib/nous)")

    p_mem_verify = mem_sub.add_parser("verify", help="Verify a soul chain, or all chains in a world")
    p_mem_verify.add_argument("--world", required=True, help="World SHA-256 (64 hex chars)")
    p_mem_verify.add_argument("--soul", default=None, help="Producing soul SHA-256; omit to verify all chains in the world")
    p_mem_verify.add_argument("--base-dir", default="/var/lib/nous", dest="base_dir", help="Memory base directory (default: /var/lib/nous)")

    p_mem_reindex = mem_sub.add_parser("reindex", help="Rebuild the derived SQLite index from signed chains")
    p_mem_reindex.add_argument("--base-dir", default="/var/lib/nous", dest="base_dir", help="Memory base directory (default: /var/lib/nous)")
    p_mem_reindex.add_argument("--db", default=None, help="Index DB path (default: /var/lib/nous/memory_index.db)")


    return ap


def cli_command_count() -> int:  # __s104_cli_command_count_v1__
    ap = build_parser()
    actions = [a for a in ap._actions if isinstance(a, argparse._SubParsersAction)]
    if not actions:
        return 0
    return len(actions[0].choices)


def cmd_pce_anchor(args: argparse.Namespace) -> int:  # __s191_pce_anchor_cmd_v1__
    import sys as _sys
    from pathlib import Path as _Path
    from pce_anchor import PceAnchorError, anchor_pce
    pce_path = _Path(args.envelope)
    out = _Path(args.out) if getattr(args, "out", None) else None
    try:
        receipt_path = anchor_pce(pce_path, out_path=out)
    except PceAnchorError as exc:
        print("REFUSED: " + str(exc), file=_sys.stderr)
        return 1
    except Exception as exc:
        print("pce-anchor ceremony failed: " + repr(exc), file=_sys.stderr)
        return 1
    print("Predetermined-change envelope anchored (pre-commitment-in-time).")
    print("  receipt: " + str(receipt_path))
    print("  evidences: the envelope existed at the RFC 3161 genTime and is")
    print("             included in the Rekor v2 transparency log.")
    print("  not evidenced: envelope adequacy, ordering vs any later change,")
    print("                 or any legal substantiality determination.")
    return 0


def cmd_build_witness(args: "argparse.Namespace") -> int:  # __s196_incd_build_witness_cmd_v1__
    import json as _json
    import sys as _sys
    from pathlib import Path as _Path

    from envelope_witness_producer import (
        assemble_witness_sidecar,
        write_witness_sidecar,
        WitnessProducerError,
    )
    from envelope_ledger import default_store_path

    if not getattr(args, "from_store", False):
        print(
            "REFUSED: build-witness requires --from-store (the store is the "
            "only fan source; explicit-JSON fan is deferred). No sidecar written.",
            file=_sys.stderr,
        )
        return 1
    try:
        note = _Path(args.checkpoint_note).read_text(encoding="utf-8")
        pin_objs = _json.loads(_Path(args.pins).read_text(encoding="utf-8"))
        if isinstance(pin_objs, dict):
            pin_objs = pin_objs.get("witnesses", pin_objs)
        cosig_lines = [
            ln for ln in _Path(args.cosig_lines).read_text(
                encoding="utf-8"
            ).splitlines() if ln.strip()
        ]
    except OSError as exc:
        print("REFUSED: build-witness input read error: " + str(exc),
              file=_sys.stderr)
        return 1
    except ValueError as exc:
        print("REFUSED: build-witness --pins is not valid JSON: " + str(exc),
              file=_sys.stderr)
        return 1

    store_path = _Path(args.store_path) if getattr(args, "store_path", None) else None
    try:
        sidecar = assemble_witness_sidecar(
            note, cosig_lines, pin_objs, int(args.threshold),
            store_path=store_path,
        )
    except WitnessProducerError as exc:
        print("REFUSED: " + str(exc), file=_sys.stderr)
        return 1

    out_path = _Path(args.witness_out) if getattr(args, "witness_out", None) else _Path("envelope.witness.json")
    write_witness_sidecar(sidecar, out_path)
    _sha = __import__("hashlib").sha256(out_path.read_bytes()).hexdigest()
    print(
        "Envelope witness sidecar assembled: " + str(out_path)
        + " (sha256 " + _sha[:16] + "..., threshold " + str(args.threshold)
        + ", " + str(len(sidecar["witnesses"])) + " pinned; EVIDENCES k-of-n "
        "non-equivocation, monitor not gate; operator pinning is a collection-"
        "time check, NOT independence -- the auditor's witness_keys.json pin is "
        "authoritative)"
    )
    return 0


def cmd_emit_request(args: "argparse.Namespace") -> int:  # __s200_emit_request_cmd_v1__
    import sys as _sys
    from pathlib import Path as _Path

    from envelope_ledger import load_log, default_store_path
    from envelope_witness_producer import emit_add_checkpoint_body
    from manifest import load_or_create_keypair, default_key_path

    try:
        prev_size = int(args.prev_size)
    except (TypeError, ValueError):
        print("REFUSED: --prev-size must be an integer", file=_sys.stderr)
        return 1
    if prev_size < 0:
        print("REFUSED: --prev-size must be >= 0", file=_sys.stderr)
        return 1

    store_path = (
        _Path(args.store_path) if getattr(args, "store_path", None)
        else default_store_path()
    )
    log = load_log(store_path)
    if not log.order:
        print(
            "REFUSED: envelope store is empty (" + str(store_path) + "); there "
            "is no committed envelope to checkpoint. Append commitments first.",
            file=_sys.stderr,
        )
        return 1

    key_path = (
        _Path(args.log_key_path) if getattr(args, "log_key_path", None)
        else (default_key_path().parent / "envelope-log.key")
    )
    try:
        log_key, _pub, resolved = load_or_create_keypair(key_path)
    except (OSError, ValueError) as exc:
        print("REFUSED: envelope-log key error: " + str(exc), file=_sys.stderr)
        return 1

    try:
        body, ckpt = emit_add_checkpoint_body(log, log_key, prev_size)
    except (ValueError, TypeError) as exc:
        print("REFUSED: " + str(exc), file=_sys.stderr)
        return 1

    out_path = (
        _Path(args.out) if getattr(args, "out", None)
        else _Path("envelope.add-checkpoint.req")
    )
    out_path.write_bytes(body)
    print(
        "Envelope add-checkpoint request emitted: " + str(out_path)
        + " (origin " + ckpt["origin"] + ", tree_size " + str(ckpt["env_size"])
        + ", old " + str(prev_size) + ", " + str(len(body)) + " bytes; log key "
        + str(resolved) + "). POST it out-of-band to the witness's add-"
        "checkpoint endpoint; feed the returned 0x04 cosignature line(s) to "
        "build-witness --assemble-only. EMITS a request; evidences nothing by "
        "itself; monitor not gate; proves nothing."
    )
    return 0


def main() -> int:  # __s104_main_uses_build_parser_v1__
    ap = build_parser()
    args = ap.parse_args()
    commands = {
        # __cost_cap_phase3b_cli_dispatch_v1__
        "prices": cmd_prices, "dossier": cmd_dossier,
        "dossier-spec": cmd_dossier_spec,  # __session77_cli_dossier_spec_wiring_v1__
        "conformance": cmd_conformance,  # __session96_cli_conformance_dispatch_v1__
        "ndec": cmd_ndec,  # __s147_u3b_ndec_dispatch_v1__
        "vsa": cmd_vsa,  # __s157_u3_cli_vsa_dispatch_v1__
        "continuity": cmd_continuity,  # __s177_p1_cli_continuity_dispatch_v1__
        "build-attest-verify": cmd_verify_release,  # __s167_p2_cli_verify_release_dispatch_v1__
        "verify-sequence": cmd_verify_sequence,  # __phase2_stage6_cli_wiring_v1__
        "verify-coverage": cmd_verify_coverage,  # __s114_coverage_cli_v1__
        "verify-cost": cmd_verify_cost,  # __s170_leg6b_verify_cost_v1__
        "pce-anchor": cmd_pce_anchor,  # __s191_pce_anchor_dispatch_v1__
        "build-witness": cmd_build_witness,  # __s196_incd_build_witness_dispatch_v1__
        "emit-request": cmd_emit_request,  # __s200_emit_request_dispatch_v1__
        "skill-export": cmd_skill_export,  # __session77_cli_skill_export_wiring_v1__
        # __cost_cap_phase3c_cli_dispatch_v1__
        "emit-smt": cmd_emit_smt,
        # __cost_cap_phase4_cli_dispatch_v1__
        # (verify dispatch is the existing cmd_verify; SMT path inside it)
        "compile": cmd_compile, "run": cmd_run, "validate": cmd_validate,
        "typecheck": cmd_typecheck, "docker": cmd_docker, "debug": cmd_debug,
        "shell": cmd_shell, "test": cmd_test, "watch": cmd_watch,
        "profile": cmd_profile, "plugins": cmd_plugins, "pkg": cmd_pkg,
        "ast": cmd_ast, "evolve": cmd_evolve, "nsp": cmd_nsp,
        "info": cmd_info, "bridge": cmd_bridge, "crossworld": cmd_crossworld, "bench": cmd_bench, "docs": cmd_docs, "fmt": cmd_fmt, "noesis": cmd_noesis, "build": cmd_build, "migrate": cmd_migrate, "init": cmd_init, "viz": cmd_viz, "lsp": cmd_lsp, "wasm": cmd_wasm, "create": cmd_create, "verify": cmd_verify, "self-compile": cmd_selfcompile, "version": cmd_version, "diff": cmd_diff, "cost": cmd_cost, "mitosis": cmd_mitosis, "immune": cmd_immune, "dream": cmd_dream, "retire": cmd_retire, "telemetry": cmd_telemetry, "symbiosis": cmd_symbiosis, "metabolism": cmd_metabolism, "consciousness": cmd_consciousness, "replay": cmd_replay, "governance": cmd_governance, "templates": cmd_templates,
        "memory": cmd_memory,  # __s106_memory_dispatch_v1__
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())




