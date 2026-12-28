from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.offline


def test_rekor_suites_do_not_share_globals():
    import test_c4_rekor_verify as reference
    import test_rekor_check as source
    assert reference.rk is not source.rk


def test_bundle_suites_do_not_share_globals():
    import test_an_js_strict_d as strict
    import test_c4_rekor_embed as embedded
    import test_p5a_policy_crosscheck as policy
    import test_p5b_verify_composite as composite
    modules = (strict._tb_check(), embedded.tb_check, policy.tb_check, composite.tb_check)
    assert len(set(modules)) == len(modules)


@pytest.mark.parametrize("reject", [False, True])
def test_composite_restores_timestamp_verifier(tmp_path, monkeypatch, reject):
    import test_p5b_verify_composite as suite
    original = suite.tb_check._tbrv_verify_rfc3161
    with monkeypatch.context() as scoped:
        if reject:
            def remove_leg(block):
                del block["rfc3161"]
                return block
            pack = suite._mutated_pack(tmp_path, scoped, remove_leg)
            suite._reject_both(pack, scoped)
        else:
            pack = suite._pack(tmp_path, scoped, "both", True, True)
            suite._tsa_roots(scoped, pack)
            suite._both_verifiers(pack, scoped)
        assert suite.tb_check._tbrv_verify_rfc3161 is not original
    assert suite.tb_check._tbrv_verify_rfc3161 is original


@pytest.mark.parametrize("host, entry", [
    ("reference", "leaf"), ("reference", "keys"),
    ("dossier", "leaf"), ("dossier", "keys"), ("dossier", "bundle"),
])
def test_assembled_verifier_rejects_duplicate_keys(tmp_path, host, entry, monkeypatch):
    import sys

    if host == "reference":
        text = (ROOT / "trace/reference/verifier.py").read_text(encoding="utf-8")
    else:
        import dossier
        text = dossier._splice_trace_bundle_check(dossier.VERIFY_OFFLINE_PY)
    path = str(tmp_path / "verify.py")
    namespace = {"__file__": path, "__name__": "offline_verifier"}
    monkeypatch.setitem(sys.modules, "conformance_verifier", None)
    exec(compile(text, path, "exec"), namespace)
    assert namespace["loads"].__globals__ is namespace
    _reject_duplicate(tmp_path, namespace, entry, namespace["StrictJsonError"])


def _reject_duplicate(tmp_path, namespace, entry, error):
    raw = b'{"a":1,"a":2}'
    with pytest.raises(error, match="duplicate key"):
        if entry == "leaf":
            namespace["_rk_parse_leaf"](raw)
        elif entry == "keys":
            keys = tmp_path / "keys.json"
            keys.write_bytes(raw)
            namespace["_rk_resolve_log_keys"](str(keys), None, None)
        else:
            namespace["_tb_jloads"](raw, "bundle")


@pytest.mark.parametrize("module,entry", [
    ("rekor_check", "leaf"), ("rekor_check", "keys"),
    ("tb_check", "leaf"), ("tb_check", "keys"), ("tb_check", "bundle"),
])
def test_direct_fragment_strict_json(tmp_path, module, entry):
    from importlib import import_module
    from conformance_verifier import StrictJsonError

    namespace = vars(import_module(module))
    _reject_duplicate(tmp_path, namespace, entry, StrictJsonError)
