"""S510: the cold audit's negative controls for the Rekor leg, under a
nous-lang that carries the INDEX leg.

scripts/cold_audit.py tampers with the bundle in copies of the served
release-VSA directory and requires build-attest-verify to fail there:
that is the evidence that the PASS on the served directory checked the
inclusion proof. Measured by the seat S510 on 2026-12-07, offline:
- with index.json in the copy, the INDEX leg (12.0.0) fails it by itself,
  so an inclusion check that accepts any proof left the control silent;
- a log_index moved by one fails at the proof's range or size check,
  before the root comparison, for 19 of the 41 tracked bundles.
The inclusion leg itself must now print FAIL (B); the copies hold no
index.json, so that their verdict rests on ROOT 2 alone (A); a second
copy flips a bit of the first proof hash, which only the root comparison
can catch, and must name the root mismatch (C).

Real bytes: the tracked release-VSA directories and the pins of
tests/fixtures/rekor_v2. The network is stubbed at _fetch_all and _run;
build-attest-verify runs in this process.

# __s510_cold_audit_control_tests_v1__
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import importlib.util
import io
import json
import shutil
import sys
from pathlib import Path

import pytest

import cli_verify_release as CVR
import rekor_v2_offline as R2

REPO = Path(__file__).resolve().parent.parent
AUDIT_PATH = REPO / "scripts" / "cold_audit.py"
RELVSA = REPO / "website" / ".well-known" / "nous" / "release-vsa"
PINS = REPO / "tests" / "fixtures" / "rekor_v2"
V = "11.0.0"
EARLY = "10.0.0"


def _bundle(v: str) -> str:
    return "nous_lang-" + v + ".rekor-v2-bundle.json"


def _load(monkeypatch):
    spec = importlib.util.spec_from_file_location("cold_audit_s510", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "cold_audit_s510", module)
    spec.loader.exec_module(module)
    return module


def _verify(bdir: Path, pins: Path) -> tuple[int, str]:
    ap = argparse.ArgumentParser()
    CVR.build_verify_release_parser(ap.add_subparsers(dest="cmd"))
    a = ap.parse_args(["build-attest-verify", "--bundle-dir", str(bdir),
                       "--pins-dir", str(pins)])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = a.func(a)
    return rc, buf.getvalue()


def _fetch(base, names, into):
    v = base.rsplit("/", 1)[1]
    assert base.endswith("/release-vsa/" + v), base
    for n in names:
        shutil.copyfile(RELVSA / v / n, Path(into) / n)


class _Runner:
    """Stands in for _run: venv and pip succeed, the TUF update leaves the
    fixture pins at the targets path, and build-attest-verify runs in this
    process on the directory named."""

    def __init__(self, module):
        self.m = module
        self.verified: list[str] = []

    def __call__(self, argv, cwd, env=None):
        argv = [str(a) for a in argv]
        if argv[1:3] == ["-m", "venv"] or ("pip" in argv and "install" in argv):
            return 0, "", ""
        if argv[-2:] == ["plumbing", "update-trust-root"]:
            d = Path(env["XDG_CACHE_HOME"]) / self.m.TUF_TARGETS_SUBDIR
            d.mkdir(parents=True, exist_ok=True)
            for f in ("trusted_root.json", "tsa_chain.pem"):
                shutil.copyfile(PINS / f, d / f)
            return 0, "", ""
        if "build-attest-verify" in argv:
            bdir = Path(cwd) / argv[argv.index("--bundle-dir") + 1]
            pins = Path(argv[argv.index("--pins-dir") + 1])
            self.verified.append(bdir.name)
            rc, out = _verify(bdir, pins)
            return rc, out, ""
        raise AssertionError("unexpected call " + repr(argv))


def _rewriting(module, copy, old, new):
    """A runner whose output for one copy has old replaced by new."""
    runner = _Runner(module)

    def run(argv, cwd, env=None):
        rc, out, err = runner(argv, cwd, env)
        if "build-attest-verify" in [str(a) for a in argv] and runner.verified[-1:] == [copy]:
            assert old in out, (copy, old)
            out = out.replace(old, new, 1)
        return rc, out, err
    return run


def _audit(module, tmp_path, monkeypatch, runner, v=V):
    monkeypatch.setattr(module, "_fetch_all", _fetch)
    monkeypatch.setattr(module, "_run", runner)
    return module.audit_release_vsa_rekor(v, tmp_path)


def _accept_any_proof(monkeypatch):
    """An inclusion check that accepts any proof."""
    monkeypatch.setattr(R2, "verify_inclusion",
                        lambda body, log_index, tree_size, proof, root: R2._hash_leaf(body))


def _no_root_comparison(monkeypatch):
    """An inclusion check that keeps the range and size checks and drops
    the comparison with the checkpoint's root."""
    def check(body, log_index, tree_size, proof, root):
        if not (0 <= log_index < tree_size):
            raise R2.VerificationError("log_index out of range")
        inner, border = R2._decomp_inclusion_proof(log_index, tree_size)
        if len(proof) != inner + border:
            raise R2.VerificationError("inclusion proof wrong size")
        return R2._hash_leaf(body)
    monkeypatch.setattr(R2, "verify_inclusion", check)


def _copies(module, tmp_path, v=V):
    rel = tmp_path / "rel"
    shutil.copytree(RELVSA / v, rel)
    for name, tamper in (("neg", "log_index"), ("neg_hash", "proof_hash")):
        module._negative_copy(rel, tmp_path / name, _bundle(v), tamper)
    return rel, tmp_path / "neg", tmp_path / "neg_hash"


def _tle(d: Path, v=V) -> dict:
    return json.loads((d / _bundle(v)).read_text(encoding="utf-8"))["transparency_log_entry"]


def test_t1_the_controls_hold_on_the_served_bytes(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    runner = _Runner(module)
    detail = _audit(module, tmp_path, monkeypatch, runner)
    assert detail.startswith("CONVERGENCE: PASS, log_index ")
    assert detail.endswith("; both tampered copies, without index.json, FAIL at the "
                           "inclusion leg")
    assert runner.verified == ["rel", "neg", "neg_hash"]
    assert (tmp_path / "rel" / "index.json").is_file()
    for name in ("neg", "neg_hash"):
        assert not (tmp_path / name / "index.json").exists()
    served = _tle(RELVSA / V)
    moved, flipped = _tle(tmp_path / "neg"), _tle(tmp_path / "neg_hash")
    assert int(moved["log_index"]) == int(served["log_index"]) + 1
    assert moved["inclusion_proof"] == served["inclusion_proof"]
    assert flipped["log_index"] == served["log_index"]
    a = base64.b64decode(served["inclusion_proof"]["hashes"][0])
    b = base64.b64decode(flipped["inclusion_proof"]["hashes"][0])
    assert bytes(x ^ y for x, y in zip(a, b)) == b"\x01" + b"\x00" * (len(a) - 1)
    assert flipped["inclusion_proof"]["hashes"][1:] == served["inclusion_proof"]["hashes"][1:]


def test_t2_an_inclusion_check_that_accepts_any_proof_is_caught(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    _accept_any_proof(monkeypatch)
    with pytest.raises(module.ColdAuditError, match="NEGATIVE CONTROL FAILED: the copy neg "):
        _audit(module, tmp_path, monkeypatch, _Runner(module))


def test_t3_with_index_json_kept_the_copy_fails_on_the_index_by_itself(tmp_path, monkeypatch):
    """The INDEX leg by itself fails a copy that keeps index.json: why the
    control now reads the inclusion leg (B) and the copies drop index.json
    (A). This describes the verifier, not the cold audit."""
    module = _load(monkeypatch)
    rel, neg, _ = _copies(module, tmp_path)
    shutil.copyfile(rel / "index.json", neg / "index.json")
    _accept_any_proof(monkeypatch)
    r = CVR.verify_convergence(neg, PINS)
    assert r["legs"]["root2_rekor_inclusion"]["status"] == "PASS"
    assert r["index_closure"]["status"] == "FAIL"
    assert r["convergence"] == "FAIL"


def test_t4_the_tampered_copies_fail_at_the_inclusion_leg(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    _, neg, neg_hash = _copies(module, tmp_path)
    details = {}
    for d in (neg, neg_hash):
        rc, out = _verify(d, PINS)
        assert rc == 1
        assert "CONVERGENCE: FAIL" in out
        m = module._INCLUSION_LEG_RE.search(out)
        assert m is not None and m.group(1) == "FAIL"
        assert "[ABSENT]  INDEX" in out
        details[d.name] = m.group(2)
    assert details["neg_hash"].startswith(
        "rekor v2 verification failed: " + module.ROOT_MISMATCH)


def test_t5_a_fail_that_is_not_the_inclusion_leg_is_not_the_control(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    run = _rewriting(module, "neg", "[FAIL]  " + module.INCLUSION_LEG,
                     "[PASS]  " + module.INCLUSION_LEG)
    with pytest.raises(module.ColdAuditError,
                       match=r"the copy neg \(log_index changed\) lacks \[FAIL\]  ROOT 2  "
                             r"rekor v2 Merkle inclusion\. ") as e:
        _audit(module, tmp_path, monkeypatch, run)
    assert "\n--- the inclusion leg ---\n  [PASS]  " + module.INCLUSION_LEG in str(e.value)
    assert "\n--- stderr ---\n" in str(e.value)


def test_t6_without_the_root_comparison_the_flipped_hash_is_caught(tmp_path, monkeypatch):
    """10.0.0's moved index fails at the size check, before the root
    comparison; only the flipped hash reaches it."""
    module = _load(monkeypatch)
    _no_root_comparison(monkeypatch)
    _, neg, _ = _copies(module, tmp_path / "direct", EARLY)
    r = CVR.verify_convergence(neg, PINS)
    assert r["legs"]["root2_rekor_inclusion"]["status"] == "FAIL"
    assert "wrong size" in r["legs"]["root2_rekor_inclusion"]["detail"]
    (tmp_path / "audit").mkdir()
    with pytest.raises(module.ColdAuditError, match="the copy neg_hash "):
        _audit(module, tmp_path / "audit", monkeypatch, _Runner(module), EARLY)


def test_t7_a_flipped_hash_that_fails_for_another_reason_is_not_the_control(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    run = _rewriting(module, "neg_hash", module.ROOT_MISMATCH, "inclusion proof wrong size")
    with pytest.raises(module.ColdAuditError,
                       match=r"the copy neg_hash \(proof_hash changed\) lacks 'inclusion root "
                             r"mismatch' in the inclusion leg's detail\. "):
        _audit(module, tmp_path, monkeypatch, run)


def test_t8_a_bundle_without_a_log_index_is_refused(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    rel = tmp_path / "rel"
    shutil.copytree(RELVSA / V, rel)
    (rel / _bundle(V)).write_text("{}", encoding="utf-8")
    with pytest.raises(module.ColdAuditError, match="no log_index to move"):
        module._negative_copy(rel, tmp_path / "neg", _bundle(V), "log_index")


def test_t9_a_bundle_without_a_proof_hash_is_refused(tmp_path, monkeypatch):
    module = _load(monkeypatch)
    rel = tmp_path / "rel"
    shutil.copytree(RELVSA / V, rel)
    doc = json.loads((rel / _bundle(V)).read_text(encoding="utf-8"))
    doc["transparency_log_entry"]["inclusion_proof"]["hashes"] = []
    (rel / _bundle(V)).write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(module.ColdAuditError, match="no inclusion-proof hash to flip"):
        module._negative_copy(rel, tmp_path / "neg_hash", _bundle(V), "proof_hash")
