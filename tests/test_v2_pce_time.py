import base64
import dataclasses
import hashlib
import json
import time

import pytest

import dossier
import manifest
import rekor_verify_v2
import tsa_verify
import test_rekor_verify_v2 as log
from local_tsa import LocalTSA, run_pinned
from pce_anchor import build_pce_anchor_receipt
from test_v2_evidence import _prepare
from test_v2_trace_bundle import _run

pytestmark = [pytest.mark.offline, pytest.mark.usefixtures("dated_shipped_prices")]


def _fixture(tmp_path, mp, *, wrong_data=False, bad_log=False):
    src, _ = _prepare(tmp_path, mp)
    tsa = LocalTSA(tmp_path / "tsa")
    data = (tmp_path / "pce.json").read_bytes()
    token = tsa.issue(data + b" " if wrong_data else data)
    with mp.context() as scoped:
        scoped.setattr(log, "ORIGIN", "pce.test")
        block, pins = log._build(data, corrupt_proof_index=0 if bad_log else None)
    receipt = build_pce_anchor_receipt(pce_bytes=data, rekor_v2_block=block,
                                       pce_rfc3161_token_der=token)
    raw = json.dumps(receipt, sort_keys=True).encode()
    (tmp_path / "pce.anchor.json").write_bytes(raw)
    path = tmp_path / "source.manifest.json"
    item, _, _ = manifest.parse_manifest_json(path.read_text())
    item = dataclasses.replace(item, pce_anchor_sha256=hashlib.sha256(raw).hexdigest(), attribution=None)
    sk, pk, _ = manifest.load_or_create_keypair(tmp_path / "fixture.key")
    path.write_text(manifest.manifest_json(item, manifest.sign_manifest(item, sk), pk))
    outer, keys = log._build(item.canonical_bytes())
    mp.setattr(rekor_verify_v2, "KNOWN_REKOR_V2_LOG_KEYS",
               {n: base64.b64encode(k.public_bytes_raw()).decode() for n, k in (keys | pins).items()})
    return src, tsa, outer


def _emit(tmp_path, mp):
    src, tsa, outer = _fixture(tmp_path, mp)
    mp.setattr(tsa_verify, "KNOWN_TSA_ROOT_CERTS", [*tsa_verify.KNOWN_TSA_ROOT_CERTS, tsa.root])
    out = tmp_path / "out"
    dossier.build_dossier(src, output=out, anchor="rekor_v2",
                          _test_rekor_anchor_v2=rekor_verify_v2.RekorAnchorV2(**outer))
    return out, tsa


def test_pce_timestamp_and_validated_change_time(tmp_path, monkeypatch):
    out, tsa = _emit(tmp_path, monkeypatch)
    root = tsa.path / "ca.pem"
    assert "PCE_ANCHOR_VERDICT_JSON" not in _run(out, 1)
    proc = run_pinned(out, root)
    assert proc.returncode == 0 and "ANCHORED-ABSOLUTE" in proc.stdout, proc.stderr
    path = out / "manifest.json"
    doc = json.loads(path.read_text())
    block = doc["transparency_log"]
    leaf = json.loads(base64.b64decode(block["body_b64"]))
    sig = base64.b64decode(leaf["spec"]["hashedRekordV002"]["signature"]["content"])
    time.sleep(1.05)
    block["rfc3161_token_b64"] = base64.b64encode(tsa.issue(sig)).decode()
    path.write_text(json.dumps(doc))
    proc = run_pinned(out, root)
    assert proc.returncode == 0 and "PCE anchor: ANCHORED." in proc.stdout, proc.stderr
    assert proc.stdout.index("Rekor v2 anchor verified") < proc.stdout.index("PCE_ANCHOR_VERDICT_JSON")
    block["inclusion_proof_hashes"][0] = base64.b64encode(bytes(32)).decode()
    path.write_text(json.dumps(doc))
    proc = run_pinned(out, root, "--allow-unanchored")
    assert proc.returncode == 1 and "PCE_ANCHOR_VERDICT_JSON" not in proc.stdout


def test_pce_timestamp_required_on_explicit_unanchored_path(tmp_path, monkeypatch):
    out, tsa = _emit(tmp_path, monkeypatch)
    path = out / "manifest.json"
    doc = json.loads(path.read_text())
    del doc["transparency_log"]
    path.write_text(json.dumps(doc))
    root = tsa.path / "ca.pem"
    proc = run_pinned(out, root, "--allow-unanchored")
    assert proc.returncode == 0 and "ANCHORED-ABSOLUTE" in proc.stdout, proc.stderr
    (out / "pce.anchor.json").unlink()
    proc = run_pinned(out, root, "--allow-unanchored")
    assert proc.returncode == 1 and "VERDICT: PASS" not in proc.stdout


@pytest.mark.parametrize("reason", ["wrong_data", "bad_log", "untrusted"])
def test_invalid_pce_refused_before_submission(tmp_path, monkeypatch, reason):
    import rekor_anchor_v2
    src, tsa, _ = _fixture(tmp_path, monkeypatch, wrong_data=reason == "wrong_data",
                           bad_log=reason == "bad_log")
    if reason != "untrusted":
        monkeypatch.setattr(tsa_verify, "KNOWN_TSA_ROOT_CERTS", [tsa.root])
    monkeypatch.setattr(rekor_anchor_v2, "anchor_manifest_to_rekor_v2",
                        lambda **kw: pytest.fail("unexpected submission"))
    expected = "inclusion" if reason == "bad_log" else "timestamp"
    with pytest.raises(dossier.DossierError, match=expected):
        dossier.build_dossier(src, output=tmp_path / "out", anchor="rekor_v2")
    assert not (tmp_path / "out").exists()


def test_offline_rechecks_signed_invalid_inclusion(tmp_path, monkeypatch):
    src, tsa, outer = _fixture(tmp_path, monkeypatch, bad_log=True)
    out = tmp_path / "out"
    monkeypatch.setattr(rekor_verify_v2, "_verify_pce_receipt", lambda *args: None)
    dossier.build_dossier(src, output=out, anchor="rekor_v2",
                          _test_rekor_anchor_v2=rekor_verify_v2.RekorAnchorV2(**outer))
    proc = run_pinned(out, tsa.path / "ca.pem")
    assert proc.returncode == 1 and "invalid inclusion" in proc.stderr, proc.stderr
    assert "PCE_ANCHOR_VERDICT_JSON" not in proc.stdout
