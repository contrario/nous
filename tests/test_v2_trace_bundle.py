import base64
import dataclasses
import json
import subprocess
import sys

import pytest

import dossier
import manifest
import rekor_verify_v2
from _v3pin import manifest_signer_args
from test_rekor_verify_v2 import _build
from test_trace_bundle_dossier_e2e import _attach_bundle_and_resign, _signed_source

pytestmark = [pytest.mark.offline, pytest.mark.usefixtures("dated_shipped_prices")]


def _emit(tmp_path, monkeypatch, *, verdict="proven", receipt=False, corrupt_token=False):
    if receipt:
        import test_trace_bundle_anchor_conformance as fixtures
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
        token = fixtures._ref_token()
        if corrupt_token:
            token = token[:-1] + bytes([token[-1] ^ 1])
        src, path = fixtures._assemble_from_reference(tmp_path, token)
    else:
        src, path = _signed_source(tmp_path)
        _attach_bundle_and_resign(tmp_path, path)
    parsed, _, _ = manifest.parse_manifest_json(path.read_text())
    if verdict != "proven":
        parsed = dataclasses.replace(parsed, verdict=verdict)
        private, public, _ = manifest.load_or_create_keypair(tmp_path / "op.key")
        path.write_text(manifest.manifest_json(
            parsed, manifest.sign_manifest(parsed, private), public), encoding="utf-8")
    block, trusted = _build(parsed.canonical_bytes())
    pins = {name: base64.b64encode(key.public_bytes_raw()).decode("ascii")
            for name, key in trusted.items()}
    monkeypatch.setattr(rekor_verify_v2, "KNOWN_REKOR_V2_LOG_KEYS", pins)
    output = tmp_path / "out"
    dossier.build_dossier(src, output=output, anchor="rekor_v2",
                          _test_rekor_anchor_v2=rekor_verify_v2.RekorAnchorV2(**block))
    return output


def _run(output, expected, *args):
    result = subprocess.run(
        [sys.executable, "-I", str(output / "verify_offline.py"),
         *manifest_signer_args(output), *args], text=True, capture_output=True)
    assert result.returncode == expected, (result.stdout, result.stderr)
    assert result.stdout.splitlines()[-1] == "CLASS: " + {0: "PASS", 1: "INTEGRITY", 3: "OUTSIDE"}[expected]
    if expected:
        assert "VERDICT: PASS" not in result.stdout
    return result.stdout + result.stderr


@pytest.mark.parametrize("verdict, expected", [("proven", 0), ("refuted", 3)])
@pytest.mark.parametrize("anchored", [True, False])
def test_v2_bundle_all_verdict_paths(tmp_path, monkeypatch, verdict, expected, anchored):
    output = _emit(tmp_path, monkeypatch, verdict=verdict)
    args = []
    if not anchored:
        path = output / "manifest.json"
        doc = json.loads(path.read_text())
        del doc["transparency_log"]
        path.write_text(json.dumps(doc))
        assert "transparency_log block missing" in _run(output, 1)
        args.append("--allow-unanchored")
    log = _run(output, expected, *args)
    assert log.count("NOUS-TRACE evidence bundle bound") == 1
    assert "verdict: VALID" in log
    assert ("Rekor v2 anchor verified" in log) == anchored
    events = output / "trace_bundle" / "trace.ndjson"
    rows = [json.loads(line) for line in events.read_text().splitlines()]
    rows[1]["body"]["model"] = "changed"
    events.write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert "SIG_INVALID" in _run(output, 1, *args)


def test_v2_bundle_receipt(tmp_path, monkeypatch):
    output = _emit(tmp_path, monkeypatch, receipt=True)
    log = _run(output, 0)
    assert "ANCHORED-ABSOLUTE" in log and "Rekor v2 anchor verified" in log
    (output / "trace_bundle.anchor.json").write_bytes(b"{}")
    assert "sha256" in _run(output, 1)


def test_v2_bundle_retains_log_and_root_checks(tmp_path, monkeypatch):
    output = _emit(tmp_path, monkeypatch)
    path = output / "manifest.json"
    original = path.read_bytes()
    doc = json.loads(original)
    doc["transparency_log"]["inclusion_proof_hashes"][0] = base64.b64encode(bytes(32)).decode()
    path.write_text(json.dumps(doc))
    assert "anchor verification failed" in _run(output, 1, "--allow-unanchored")
    path.write_bytes(original)
    root = output / "trace_bundle" / "manifest.json"
    root.write_bytes(b"{}")
    assert "sha256 does not match" in _run(output, 1)
    root.unlink()
    assert "missing evidence" in _run(output, 1)


def test_v2_bundle_preserves_author_source_pricing_and_timestamp_checks(tmp_path, monkeypatch):
    output = _emit(tmp_path, monkeypatch)
    path = output / "manifest.json"
    original = path.read_bytes()
    doc = json.loads(original)
    doc["trace_bundle_sha256"] = "0" * 64
    path.write_text(json.dumps(doc))
    assert "signature does NOT verify" in _run(output, 1)
    path.write_bytes(original)
    for name in ("source.nous", "pricing.canonical.json"):
        artifact = output / name
        saved = artifact.read_bytes()
        artifact.write_bytes(saved + b"\n")
        assert "NOUS-TRACE evidence bundle bound" not in _run(output, 1)
        artifact.write_bytes(saved)
    doc = json.loads(original)
    doc["transparency_log"]["rfc3161_token_b64"] = "AQID"
    path.write_text(json.dumps(doc))
    assert "timestamp" in _run(output, 1).lower()


def test_v2_bundle_receipt_requires_bundle():
    from offline_verifier_builder import OfflineVerifierBuildError, build_offline_verifier_v2
    with pytest.raises(OfflineVerifierBuildError, match="requires trace_bundle"):
        build_offline_verifier_v2(trace_bundle_anchor_source=dossier._TRACE_BUNDLE_ANCHOR_CHECK_EMBED)


def test_v2_bundle_assembly_names_and_single_copy():
    from codegen import check_undefined_names
    from offline_verifier_builder import build_offline_verifier_v2
    pytest.importorskip("pyflakes")
    for receipt in (None, dossier._TRACE_BUNDLE_ANCHOR_CHECK_EMBED):
        code = build_offline_verifier_v2(
            trace_bundle_source=dossier._TRACE_BUNDLE_CHECK_EMBED,
            trace_bundle_anchor_source=receipt)
        assert code.count(dossier._TRACE_BUNDLE_CHECK_EMBED) == 1
        assert code.count(dossier._TRACE_BUNDLE_ANCHOR_CHECK_EMBED) == int(receipt is not None)
        assert not check_undefined_names(code, "verify_offline.py", required=True)


def test_v2_bundle_rejects_bad_token_even_with_matching_receipt_hash(tmp_path, monkeypatch):
    output = _emit(tmp_path, monkeypatch, receipt=True, corrupt_token=True)
    log = _run(output, 1)
    assert "ANCHORED-ABSOLUTE" not in log and "verdict: VALID" in log


def test_v2_bundle_incomplete_stays_a_monitor_finding(tmp_path, monkeypatch):
    import test_trace_bundle_dossier_e2e as fixture
    from test_trace_bundle_dossier import _build_incomplete_pack

    def incomplete(pack_dir, keys_dir):
        _build_incomplete_pack(pack_dir.parent).rename(pack_dir)

    monkeypatch.setattr(fixture, "_build_pack", incomplete)
    output = _emit(tmp_path, monkeypatch)
    log = _run(output, 0)
    assert "INCOMPLETE" in log and "Rekor v2 anchor verified" in log
