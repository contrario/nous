"""End-to-end: the REAL build_dossier carries a NOUS-TRACE bundle.

The conformance test (test_trace_bundle_dossier) exercises the embed + splice
against a hand-built manifest. This test closes the remaining gap: it drives
the PRODUCTION path -- cmd_verify signs a manifest, a real trace pack is placed
as trace_bundle/ next to it, the manifest is re-signed with trace_bundle_sha256
set, build_dossier() runs, and the emitted verify_offline.py is executed. It
proves the field round-trips sign -> parse_manifest_json -> carry -> sha-gate ->
copytree -> splice -> verify, which the hand-built manifest cannot exercise
(it never routes through parse_manifest_json, where a missing parse-side
hydration silently drops the field).

importorskip keeps this green-on-server and skipped where the pipeline modules
are not importable.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent.parent))

import dataclasses
import hashlib
import json
import shutil
import subprocess
from _v3pin import manifest_signer_args  # __nt_v3_classes_tests_v1__
import sys

import pytest

manifest_mod = pytest.importorskip("manifest")
trace_bridge = pytest.importorskip("trace_bridge")
dossier = pytest.importorskip("dossier")
cli_verify = pytest.importorskip("cli_verify")
pytest.importorskip("z3")

pytestmark = pytest.mark.usefixtures("dated_shipped_prices")  # __s371_a2_dated_v1__

_REPO = _Path(__file__).resolve().parent.parent
_TEMPLATE = _REPO / "templates" / "cost_cap_with_souls.nous"


def _build_pack(pack_dir, keys_dir):
    pred = {"op": "or", "args": [
        {"op": "<=", "left": {"var": "amt"}, "right": {"int": 100}},
        {"var": "approved"}]}
    obls = [{"label": "cap", "predicate": pred,
             "variables": [{"name": "amt", "type": "int"},
                           {"name": "approved", "type": "bool"}],
             "assurance": "declared", "proof_artifact": None,
             "dossier_ref": None}]
    with trace_bridge.TraceBridge(str(pack_dir), "actor", obls,
                                  str(keys_dir)) as tb:
        tb.llm_call("m", "prov", "de" * 32, input_bytes=b"{}")
        tb.policy_check("cap", {"amt": 42, "approved": False})
        tb.checkpoint()


def _signed_source(tmp_path):
    if not _TEMPLATE.is_file():
        pytest.skip("cost_cap_with_souls.nous template not present")
    src = tmp_path / "source.nous"
    shutil.copy2(_TEMPLATE, src)

    class Args:
        file = str(src)
        smt = True
        prices = None
        timeout_ms = 30000
        no_manifest = False
        manifest_out = None
        key_path = str(tmp_path / "op.key")  # __an_js_tmp_keys_v1__
        smt_margin = 0
        no_lint = True
        lint_strict = False
        lint_error_on = None

    if cli_verify.cmd_verify(Args()) != 0:
        pytest.fail("cmd_verify could not prove the template")
    return src, src.with_suffix(".manifest.json")


def _attach_bundle_and_resign(tmp_path, manifest_path):
    _build_pack(tmp_path / "trace_bundle", tmp_path / "keys")
    tbm = (tmp_path / "trace_bundle" / "manifest.json").read_bytes()
    tb_sha = hashlib.sha256(tbm).hexdigest()
    parsed, _sig, _pub = manifest_mod.parse_manifest_json(
        manifest_path.read_text(encoding="utf-8"))
    parsed = dataclasses.replace(parsed, trace_bundle_sha256=tb_sha)
    priv, pub, _kp = manifest_mod.load_or_create_keypair(
        tmp_path / "op.key")  # __an_js_tmp_keys_v1__
    manifest_path.write_text(
        manifest_mod.manifest_json(
            parsed, manifest_mod.sign_manifest(parsed, priv), pub),
        encoding="utf-8")
    return tb_sha


def _run(output_dir):
    r = subprocess.run(
        [sys.executable, str(output_dir / "verify_offline.py")]
        + manifest_signer_args(output_dir),
        capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def test_build_dossier_carries_trace_bundle_valid(tmp_path):
    src, manifest_path = _signed_source(tmp_path)
    tb_sha = _attach_bundle_and_resign(tmp_path, manifest_path)

    output = tmp_path / "out"
    dossier.build_dossier(src, output=output)

    # bundle copied into the output, declared file present
    assert (output / "trace_bundle" / "manifest.json").is_file()
    assert (output / "verify_offline.py").is_file()
    # the signed dossier manifest actually carries the field
    out_manifest = json.loads(
        (output / "manifest.json").read_text(encoding="utf-8"))
    assert out_manifest.get("trace_bundle_sha256") == tb_sha

    rc, out, err = _run(output)
    assert rc == 0, (out, err)
    assert "NOUS-TRACE evidence bundle bound to the dossier manifest" in out
    assert "verdict: VALID" in out


def test_build_dossier_trace_bundle_tamper_fails(tmp_path):
    src, manifest_path = _signed_source(tmp_path)
    _attach_bundle_and_resign(tmp_path, manifest_path)

    output = tmp_path / "out"
    dossier.build_dossier(src, output=output)

    tf = output / "trace_bundle" / "trace.ndjson"
    ev = [json.loads(x) for x in tf.read_text().splitlines() if x.strip()]
    ev[1]["body"]["model"] = "x"
    tf.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n"
                          for e in ev), encoding="utf-8")

    rc, out, err = _run(output)
    assert rc == 1 and "SIG_INVALID" in err, (rc, out, err)


def test_builders_use_only_tmp_keys(tmp_path, monkeypatch):
    # __an_js_tmp_keys_v1__ a test uses only keys it makes under
    # tmp_path; never the default key path, which prefers XDG_DATA_HOME
    # over the HOME the dated-prices fixture isolates.
    xdg = tmp_path / "xdg"
    xdg.mkdir()
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg))
    _src, manifest_path = _signed_source(tmp_path)
    _attach_bundle_and_resign(tmp_path, manifest_path)
    made = sorted(p.relative_to(xdg).as_posix()
                  for p in xdg.rglob("*") if p.is_file())
    assert made == [], made


def test_v2_missing_bundle_checker_refused_before_rekor_submission(tmp_path, monkeypatch):
    import rekor_anchor_v2

    src, manifest_path = _signed_source(tmp_path)
    _attach_bundle_and_resign(tmp_path, manifest_path)
    output = tmp_path / "out"

    def unexpected_submission(**kwargs):
        pytest.fail("Rekor submission reached before verifier composition")

    monkeypatch.setattr(dossier, "_TRACE_BUNDLE_CHECK_EMBED", "")
    monkeypatch.setattr(rekor_anchor_v2, "anchor_manifest_to_rekor_v2", unexpected_submission)
    with pytest.raises(dossier.DossierError, match="trace_bundle"):
        dossier.build_dossier(src, output=output, anchor="rekor_v2")
    assert not output.exists()
    assert not list(tmp_path.glob(".out.staging-*"))


def test_v2_bundle_cannot_drop_trace_check_with_supplied_anchor(tmp_path):
    from test_s93_dossier_rekor_v2_emit import _fake_v2_anchor

    src, manifest_path = _signed_source(tmp_path)
    _attach_bundle_and_resign(tmp_path, manifest_path)
    output = tmp_path / "out"
    dossier.build_dossier(src, output=output, anchor="rekor_v2",
                          _test_rekor_anchor_v2=_fake_v2_anchor())
    rc, out, err = _run(output)
    assert rc == 1 and "VERDICT: PASS" not in out
    assert "NOUS-TRACE evidence bundle bound" in out
    assert "anchor verification failed" in err


def test_rekor_v1_splice_error_precedes_submission(tmp_path, monkeypatch):
    import rekor_anchor

    src, manifest_path = _signed_source(tmp_path)
    _attach_bundle_and_resign(tmp_path, manifest_path)
    output = tmp_path / "out"

    def unexpected_submission(**kwargs):
        pytest.fail("Rekor submission reached despite invalid template")

    monkeypatch.setattr(rekor_anchor, "anchor_manifest_to_rekor", unexpected_submission)
    monkeypatch.setattr(dossier, "VERIFY_OFFLINE_PY_WITH_REKOR", "")
    with pytest.raises(dossier.DossierError, match="anchor=rekor: trace_bundle"):
        dossier.build_dossier(src, output=output, anchor="rekor")
    assert not output.exists()
