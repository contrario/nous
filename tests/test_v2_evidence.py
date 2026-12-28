import base64
import dataclasses
import hashlib
import json

import pytest

import dossier
import manifest
import rekor_verify_v2
import test_s196_envelope_witness_producer as ew
import test_s207_closure_witness as cw
from test_rekor_verify_v2 import _build
from test_s171_materiality_e2e import _materiality_doc
from test_s180_attribution import _attestation_for
from test_s190_pce_producer import _current_canon
from test_s191_pce_anchor_dossier import _anchor_doc, _env_doc
from test_trace_bundle_anchor_conformance import _assemble_from_reference, _ref_token
from test_v2_trace_bundle import _run

pytestmark = [pytest.mark.offline, pytest.mark.usefixtures("dated_shipped_prices")]


def _closure():
    root = cw._closure_root()
    cp, index, count, proof, _ = cw._witnessed_log(root)
    key = ew.Ed25519PrivateKey.generate()
    name = "test-witness.example"
    line = ew.CC.build_cosignature_line(cp["note_text_bytes"], name, key, 1787000000)
    return dict(
        closure_witness_schema_version=1, policy_id=cw.POLICY, interval_start=cw.START,
        interval_end=cw.END, root=root, checkpoint_note=cp["envelope_note"].rstrip()+"\n"+line+"\n",
        log_index=index, tree_size=count, threshold=1,
        inclusion_proof=[base64.b64encode(h).decode() for h in proof],
        witnesses=[dict(name=name, pubkey_b64=ew._raw_pub_b64(key))],
    )


def _prepare(tmp_path, monkeypatch, *, attribution="attested", verdict="proven", receipt=False):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("NOUS_WITNESS_KEYS", raising=False)
    src, path = _assemble_from_reference(tmp_path, _ref_token())
    original, _, _ = manifest.parse_manifest_json(path.read_text())

    def save(name, value):
        raw = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
        (tmp_path / name).write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    baseline = save("baseline.canon", _current_canon(tmp_path, src).encode())
    pce = save("pce.json", _env_doc(baseline))
    note, lines, pins, store, _, _ = ew._ceremony(tmp_path)
    envelope = ew.PROD.assemble_witness_sidecar(note, lines, pins, 2, store_path=store)
    item = dataclasses.replace(
        original, verdict=verdict, pce_sha256=pce,
        pce_anchor_sha256=save("pce.anchor.json", _anchor_doc(pce)) if receipt else None,
        materiality_sha256=save("materiality.json", _materiality_doc("minor")),
        envelope_witness_sha256=save("envelope.witness.json", envelope),
        closure_witness_sha256=save("closure.witness.json", _closure()),
    )
    if attribution == "asserted":
        attr = manifest.Attribution("fixture", "operator", "test", "asserted")
    else:
        digest = item.run_digest() if attribution == "attested" else "0" * 64
        attr, _ = _attestation_for(digest, ew.Ed25519PrivateKey.generate())
    item = dataclasses.replace(item, attribution=attr)
    sk, pk, _ = manifest.load_or_create_keypair(tmp_path / "fixture.key")
    path.write_text(manifest.manifest_json(item, manifest.sign_manifest(item, sk), pk))
    block, keys = _build(item.canonical_bytes())
    monkeypatch.setattr(rekor_verify_v2, "KNOWN_REKOR_V2_LOG_KEYS",
                        {n: base64.b64encode(k.public_bytes_raw()).decode() for n, k in keys.items()})
    return src, rekor_verify_v2.RekorAnchorV2(**block)


def _emit(tmp_path, monkeypatch, **options):
    src, block = _prepare(tmp_path, monkeypatch, **options)
    out = tmp_path / "out"
    dossier.build_dossier(src, output=out, anchor="rekor_v2", _test_rekor_anchor_v2=block)
    return out


@pytest.mark.parametrize("verdict, expected", [("proven", 0), ("refuted", 3)])
def test_v2_all_checks_run_before_verdict(tmp_path, monkeypatch, verdict, expected):
    out = _emit(tmp_path, monkeypatch, verdict=verdict)
    log = _run(out, expected)
    for marker in ("materiality classification bound", "PCE verdict: WITHIN",
                   "envelope witness evidence bound", "closure witness evidence bound",
                   "NOUS-TRACE evidence bundle bound", "ANCHORED-ABSOLUTE",
                   "authorizer co-signature verified", "Rekor v2 anchor verified"):
        assert log.count(marker) == 1, (marker, log)
    assert log.count("witness quorum: MET") == 2
    for name in ("materiality.json", "pce.json", "baseline.canon", "spec.canon",
                 "envelope.witness.json", "closure.witness.json"):
        path = out / name
        raw = path.read_bytes()
        path.write_bytes(raw + b"\n")
        assert name + " sha256 does not match" in _run(out, 1)
        path.write_bytes(raw)


def test_v2_wrong_run_receipt_is_rejected(tmp_path, monkeypatch):
    out = _emit(tmp_path, monkeypatch, attribution="wrong_run")
    assert "run_digest does not match" in _run(out, 1)


def test_v2_assertion_and_unanchored_bundle(tmp_path, monkeypatch):
    out = _emit(tmp_path, monkeypatch, attribution="asserted")
    path = out / "manifest.json"
    doc = json.loads(path.read_text())
    del doc["transparency_log"]
    path.write_text(json.dumps(doc))
    log = _run(out, 0, "--allow-unanchored")
    assert "UNVERIFIED attribution (asserted)" in log
    assert "authorizer co-signature verified" not in log
    (out / "materiality.json").unlink()
    assert "materiality.json is missing" in _run(out, 1, "--allow-unanchored")


def test_v2_pce_receipt_stops_before_submission(tmp_path, monkeypatch):
    import rekor_anchor_v2
    src, _ = _prepare(tmp_path, monkeypatch, receipt=True)
    monkeypatch.setattr(rekor_anchor_v2, "anchor_manifest_to_rekor_v2",
                        lambda **kw: pytest.fail("unexpected submission"))
    with pytest.raises(dossier.DossierError, match="pce_anchor"):
        dossier.build_dossier(src, output=tmp_path / "out", anchor="rekor_v2")
    assert not (tmp_path / "out").exists()
