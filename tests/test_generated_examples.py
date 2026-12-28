import asyncio
from pathlib import Path

import pytest

import dossier
import fullstack_builders_generated as builders
from codegen import check_undefined_names, generate_python
from parser import parse_nous_file
from validator import validate_program

ROOT = Path(__file__).resolve().parents[1]


def check_names(source, name):
    compile(source, name, "exec")
    pytest.importorskip("pyflakes")
    assert not check_undefined_names(source, name, required=True)


@pytest.mark.parametrize("name", [
    "cross_world_command", "cross_world_test", "gate_alpha", "noesis_alpha",
    "test_distributed",
])
def test_examples_generate_without_unbound_names(name):
    path = ROOT / (name + ".nous")
    program = parse_nous_file(path)
    errors = [e.code for e in validate_program(program).errors]
    assert errors == (["S003"] if name == "test_distributed" else [])
    check_names(generate_python(program), path.name)


@pytest.mark.parametrize("name", sorted(
    k for k, v in vars(dossier).items()
    if k.startswith("VERIFY_OFFLINE_PY") and isinstance(v, str)
))
def test_assembled_trace_verifier_names(name):
    check_names(dossier._splice_trace_bundle_check(getattr(dossier, name)), name)


def test_reference_verifier_names():
    path = ROOT / "trace/reference/verifier.py"
    check_names(path.read_text(encoding="utf-8"), str(path))


def test_builders_one_request_one_reply():
    async def run():
        rt = builders.build_runtime()
        task = asyncio.create_task(rt.run(install_signal_handlers=False))
        try:
            prompt = await asyncio.wait_for(
                rt.channels.receive("LovableExpert_PromptSequence"), 3)
            assert prompt.source == "LovableExpert"
            assert prompt.depends_on is None
            assert prompt.step_number == 1
        finally:
            await rt.shutdown()
            await asyncio.wait_for(task, 3)

    asyncio.run(run())


def test_builders_no_auth():
    async def run():
        rt = builders.build_runtime()
        request = builders.SchemaRequest(
            tables=[], auth_flow="none", realtime_needed=False,
            rls_requirements="user owns data", source="LovableExpert")
        await builders.Soul_SupabaseExpert(rt).deliver(request)
        reply = await rt.channels.receive("SupabaseExpert_SchemaReady", timeout=1)
        assert reply.edge_functions is None
        assert reply.source == "SupabaseExpert"

    asyncio.run(run())


def test_listener_recovery_does_not_consume_next_request():
    async def run():
        rt = builders.build_runtime()
        listener = builders.Soul_SupabaseExpert(rt)
        request = builders.SchemaRequest(
            tables="profiles", auth_flow="password", realtime_needed=False,
            rls_requirements="user owns data", source="LovableExpert")
        channel = "LovableExpert_SchemaRequest"
        await rt.channels.send(channel, request)
        assert not await asyncio.wait_for(listener.heal(TimeoutError("timeout")), 1)
        assert await rt.channels.receive(channel, timeout=1) is request

    asyncio.run(run())
