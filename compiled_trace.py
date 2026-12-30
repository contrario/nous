"""Compiled-path conformance trace (S105 U4).

Runs a NOUS program through the codegen/compiled runtime and emits a signed
TraceEnvelope, using the same nous_trace recorder contract as the interpreter
path. Message events are recorded at the runtime ChannelRegistry.send
choke-point (wired in S105 U2); llm_call events and per-soul attribution are
authoritatively deferred (soul is the reserved "unknown_soul" sentinel).

The emitted module and codegen are not modified by this path; the recorder is
injected post-construction into the runtime built by build_runtime(), so the
57-template codegen byte-identity gate is unaffected.

# __s105_compiled_trace_module_v1__
"""
from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )
    from nous_trace import TraceEnvelope


class CompiledTraceError(RuntimeError):
    """Raised when the compiled trace path cannot produce a trace."""


def run_compiled_with_trace(
    source: str,
    max_cycles: int = 1,
    private_key: "Optional[Ed25519PrivateKey]" = None,
    consult_memory: bool = False,
    apply_remedy: bool = False,  # __s111_u6_ct_sig_v1__
    evidence_pack: "Optional[str]" = None,  # __nous_trace_bridge_seam_v1__
    evidence_keys_dir: "Optional[str]" = None,
    evidence_obligations: "Optional[list]" = None,
) -> "TraceEnvelope":
    """Compile source, run the compiled runtime bounded, return a signed trace.

    Drives each soul's real _instinct() for max_cycles. Hermetic: with no
    LLM keys present the compiled cognition completes without network calls.
    Raises CompiledTraceError for an empty source or a max_cycles below 1,
    and when the source does not parse, declares no world, fails
    validation or cannot be priced for its subject binding, or when no
    import spec can be built for the emitted module or it has no
    build_runtime(). Other errors, such as a pricing table that does not
    load, an error while the emitted module executes or builds its
    runtime, or a memory consultation refusal, propagate unchanged.
    """
    if not isinstance(source, str) or len(source) < 1:
        raise CompiledTraceError("source must be a non-empty string")
    if not isinstance(max_cycles, int) or max_cycles < 1:
        raise CompiledTraceError("max_cycles must be a positive integer")

    from parser import parse_nous
    from validator import NousValidator
    from codegen import NousCodeGen
    from trace_recorder import TraceRecorder
    from run_shas import compute_run_shas
    import _version

    try:  # __s367_ct_parse_typed_v1__
        program = parse_nous(source)
    except Exception as exc:
        raise CompiledTraceError(f"parse failed: {exc}") from exc
    if program.world is None:
        raise CompiledTraceError("program declares no world")
    vresult = NousValidator(program).validate()
    if not vresult.ok:
        codes = ", ".join(e.code for e in vresult.errors)
        raise CompiledTraceError(f"validation failed: {codes}")

    code = NousCodeGen(program).generate()
    from run_shas import compute_run_gated_actions  # __s142_u3_ct_gated_v1__
    from run_shas import RunShasError  # __s367_ct_binding_typed_v1__
    from smt_emit import EmitError
    try:
        src_sha, smt_sha, pricing_sha = compute_run_shas(source)
        _gated = compute_run_gated_actions(source)
    except (EmitError, RunShasError) as exc:
        raise CompiledTraceError(
            f"cannot derive the trace subject binding: {exc}"
        ) from exc
    recorder = TraceRecorder(
        _version.__version__,
        program.world.name,
        src_sha,
        smt_sha,
        pricing_sha,
        gated_actions=_gated,
    )
    _bridge = None  # __nous_trace_bridge_seam_v1__
    if evidence_pack is not None:
        from trace_bridge import TraceBridge
        _keys_dir = evidence_keys_dir or os.path.join(
            os.path.dirname(os.path.abspath(evidence_pack)), "trace_keys"
        )
        _bridge = TraceBridge(
            evidence_pack,
            "nous.compiled/" + program.world.name,
            evidence_obligations or [],
            _keys_dir,
            dossier_ref="nous://run/" + src_sha,
        )
    if consult_memory:  # __s107_u4_compiled_consult_v1__
        from pathlib import Path as _Path
        import os as _os_env  # __s112_u7_membase_compiled_v2__
        _mem_base = _Path(
            _os_env.environ.get("NOUS_MEMORY_BASE_DIR", "/var/lib/nous")
        )
        from run_identity import (
            MemoryConsultationError as _MCErr,
            build_run_consultation as _build_consult,
        )
        if len(program.souls) != 1:
            raise _MCErr(
                "Phase 1 memory consultation requires exactly 1 "
                "soul defined in the world (found "
                + str(len(program.souls)) + ")"
            )
        recorder.set_memory_consultation(
            consultation=_build_consult(
                program.world.name,
                program.souls[0].name,
                base_dir=_mem_base,
            )
        )
        if apply_remedy:  # __s111_u6_ct_wrap_v1__
            from run_identity import (
                build_run_remedy_application as _build_remedy,
            )
            _ra = _build_remedy(
                program.world.name,
                program.souls[0].name,
                list(program.souls),
                base_dir=_mem_base,
            )
            if _ra is not None:
                recorder.set_remedy_application(remedy_application=_ra)

    fd, tmp = tempfile.mkstemp(suffix=".py", prefix="_compiled_trace_", dir=tempfile.gettempdir())
    os.close(fd)
    try:
        Path(tmp).write_text(code, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("_compiled_trace_mod", tmp)
        if spec is None or spec.loader is None:
            raise CompiledTraceError("could not load emitted module spec")
        mod = importlib.util.module_from_spec(spec)
        # Throwaway single-use module: suppress bytecode cache so the
        # import machinery never writes /tmp/__pycache__/*.pyc (orphaned
        # by the os.unlink(tmp) below, which only removes the .py source).
        _prev_dwb = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = _prev_dwb
        if not hasattr(mod, "build_runtime"):
            raise CompiledTraceError("emitted module has no build_runtime()")
        runtime = mod.build_runtime()
        runtime.channels._trace_ctx = recorder

        from intervention import InterventionError
        from runtime import _ACTIVE_SOUL  # __s118_u2_driver_attribution_v1__

        async def _drive() -> None:
            for _cycle in range(max_cycles):
                for runner in runtime._runners:
                    _token = _ACTIVE_SOUL.set(runner.name)
                    try:
                        try:
                            await runner._instinct()
                        except InterventionError as _stop:  # __s525_no_trace_of_a_stop_v1__
                            raise CompiledTraceError(
                                f"a policy ended the cycle of {runner.name} "
                                f"({_stop}); the signed trace has no event for "
                                "a policy decision, so none is written"
                            ) from _stop
                        recorder.record_llm_call(runner.name, 0, 0, 0)
                        if _bridge is not None:  # __nous_trace_bridge_seam_v1__
                            _bridge.llm_call(
                                "instinct:" + runner.name,
                                "compiled-hermetic",
                                src_sha,
                            )
                    finally:
                        _ACTIVE_SOUL.reset(_token)

        try:
            asyncio.run(_drive())
        except BaseException as _exc:  # __nous_trace_bridge_seam_v1__
            if _bridge is not None:
                try:
                    _bridge.error(type(_exc).__name__, str(_exc)[:500])
                    _bridge.finalize(outcome="error")
                except Exception:
                    pass
            raise
    finally:
        os.unlink(tmp)

    if private_key is None:  # __s105_u4_ephemeral_sign_v1__
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey,
        )
        private_key = Ed25519PrivateKey.generate()
    _envelope = recorder.finalize(private_key=private_key)
    if _bridge is not None:  # __nous_trace_bridge_seam_v1__
        import hashlib as _hl
        from trace_bridge import jcs as _jcs
        try:
            _env_bytes = _envelope.model_dump_json().encode("utf-8")
        except AttributeError:
            _env_bytes = _envelope.json().encode("utf-8")
        _bridge.tool_call(
            "nous_trace.finalize",
            "compiled_trace",
            output_bytes=_jcs(
                {"envelope_sha256": _hl.sha256(_env_bytes).hexdigest()}
            ).encode("utf-8"),
        )
        _bridge.finalize(outcome="completed")
    return _envelope


def anchor_compiled_run(
    source: str,
    max_cycles: int = 1,
    private_key: "Optional[Ed25519PrivateKey]" = None,
    *,
    client: "Optional[Any]" = None,
    _test_anchor: "Optional[Any]" = None,
) -> "tuple[Any, Any]":  # __s105_anchor_compiled_run_v1__
    """Run the compiled path, sign the trace, and anchor it to Rekor v2.

    Returns (TraceEnvelope, RekorAnchorV2). The envelope is signed (ephemeral
    Ed25519 when private_key is None); the anchor is detached. _test_anchor is
    a private hook forwarded to trace_anchor for offline testing.
    """
    from trace_anchor import anchor_trace_to_rekor_v2

    envelope = run_compiled_with_trace(
        source, max_cycles=max_cycles, private_key=private_key
    )
    anchor = anchor_trace_to_rekor_v2(
        envelope, client=client, _test_anchor=_test_anchor
    )
    return envelope, anchor
