"""S171 Leg 6b: producer functional test -- `nous verify --materiality-against`.

Exercises the wired producer end to end through the real cmd_verify:
  - --materiality-against PRIOR classifies the current build vs PRIOR and emits
    a sha-pinned materiality.json next to the manifest; build_dossier carries
    it and the emitted verifier authenticates the verdict and routes it.
  - minor (identical prior, default threshold) -> Article 12 route.
  - material (identical prior, threshold 0.0 so cost delta 0.0 >= 0.0) ->
    supersedes route.
  - --materiality-against + --gap-witness -> refused, no manifest written.
  - omitted -> no materiality.json, no manifest field (byte-identical path).

# __s171_materiality_producer_v1__
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from _v3pin import manifest_signer_args  # __nt_v3_classes_tests_v1__
import sys
from pathlib import Path

import pytest

from cli_verify import cmd_verify
from dossier import build_dossier

pytestmark = pytest.mark.usefixtures("dated_shipped_prices")  # __s374_a3_dated_v1__

TEMPLATE = Path(__file__).resolve().parent.parent / (
    "aml_transaction_governance.nous"
)

UNCOVERED_THRESHOLD = "amount > 5000"


class _Args:
    smt = True
    prices = None
    timeout_ms = 30000
    no_manifest = False
    smt_margin = 0
    no_lint = True
    lint_strict = False
    lint_error_on = None
    supersedes = None
    chain_coverage = None
    gap_witness = False
    coverage_threshold = None
    materiality_against = None
    materiality_threshold_pct = 10.0

    def __init__(self, **over: object) -> None:
        for k, v in over.items():
            setattr(self, k, v)


def _prior_and_current(tmp_path: Path) -> tuple[Path, Path]:
    prior = tmp_path / "prior.nous"
    prior.write_bytes(TEMPLATE.read_bytes())
    src = tmp_path / "source.nous"
    src.write_bytes(TEMPLATE.read_bytes())
    return prior, src


def _run_verifier(out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(out / "verify_offline.py")]
        + manifest_signer_args(out),
        capture_output=True,
        text=True,
    )


def test_producer_minor_emits_and_dossier_routes_article_12(tmp_path):
    if not TEMPLATE.is_file():
        pytest.skip("aml demo source not present")
    prior, src = _prior_and_current(tmp_path)
    mout = tmp_path / "source.manifest.json"
    rc = cmd_verify(
        _Args(
            file=str(src),
            manifest_out=str(mout),
            key_path=str(tmp_path / "signing.key"),
            materiality_against=str(prior),
        )
    )
    assert rc == 0
    mat = tmp_path / "materiality.json"
    assert mat.is_file()
    verdict = json.loads(mat.read_text())
    assert verdict["verdict"] == "minor"
    doc = json.loads(mout.read_text())
    assert (
        hashlib.sha256(mat.read_bytes()).hexdigest()
        == doc["materiality_sha256"]
    )

    out = tmp_path / "out"
    build_dossier(src, manifest=mout, output=out)
    proc = _run_verifier(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "materiality classification bound to the manifest" in proc.stdout
    assert "Article 12" in proc.stdout


def test_producer_material_via_zero_threshold_routes_supersedes(tmp_path):
    if not TEMPLATE.is_file():
        pytest.skip("aml demo source not present")
    prior, src = _prior_and_current(tmp_path)
    mout = tmp_path / "source.manifest.json"
    rc = cmd_verify(
        _Args(
            file=str(src),
            manifest_out=str(mout),
            key_path=str(tmp_path / "signing.key"),
            materiality_against=str(prior),
            materiality_threshold_pct=0.0,
        )
    )
    assert rc == 0
    verdict = json.loads((tmp_path / "materiality.json").read_text())
    assert verdict["verdict"] == "material"

    out = tmp_path / "out"
    build_dossier(src, manifest=mout, output=out)
    proc = _run_verifier(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "MATERIAL change" in proc.stdout
    assert "supersedes" in proc.stdout


def test_producer_refused_with_gap_witness(tmp_path):
    if not TEMPLATE.is_file():
        pytest.skip("aml demo source not present")
    prior, src = _prior_and_current(tmp_path)
    mout = tmp_path / "source.manifest.json"
    rc = cmd_verify(
        _Args(
            file=str(src),
            manifest_out=str(mout),
            key_path=str(tmp_path / "signing.key"),
            coverage_threshold=UNCOVERED_THRESHOLD,
            gap_witness=True,
            materiality_against=str(prior),
        )
    )
    assert rc == 1
    assert not (tmp_path / "materiality.json").is_file()


def test_producer_omitted_is_byte_identical_path(tmp_path):
    if not TEMPLATE.is_file():
        pytest.skip("aml demo source not present")
    _prior, src = _prior_and_current(tmp_path)
    mout = tmp_path / "source.manifest.json"
    rc = cmd_verify(
        _Args(
            file=str(src),
            manifest_out=str(mout),
            key_path=str(tmp_path / "signing.key"),
        )
    )
    assert rc == 0
    assert not (tmp_path / "materiality.json").is_file()
    doc = json.loads(mout.read_text())
    assert "materiality_sha256" not in doc


@pytest.mark.parametrize("threshold", [None, float("nan"), float("inf"), float("-inf")])
def test_unencodable_classification_refused_before_signing(tmp_path, capsys, threshold):
    prior, src = _prior_and_current(tmp_path)
    if threshold is None:
        prior.write_text(prior.read_text().replace("claude-haiku-4-5", "missing-model"))
    mout = tmp_path / "source.manifest.json"
    key = tmp_path / "signing.key"
    rc = cmd_verify(_Args(
        file=str(src), manifest_out=str(mout), key_path=str(key),
        materiality_against=str(prior),
        materiality_threshold_pct=10.0 if threshold is None else threshold,
    ))
    assert rc == 1
    assert ("indeterminate" if threshold is None else "finite") in capsys.readouterr().err
    assert not key.exists() and not mout.exists()
    assert not (tmp_path / "materiality.json").exists()


def test_independent_material_trigger_with_unknown_price_round_trips(tmp_path):
    prior, src = _prior_and_current(tmp_path)
    prior.write_text(prior.read_text() + "\nsoul Retired {\n    mind: missing-model @ Tier1\n}\n")
    mout = tmp_path / "source.manifest.json"
    rc = cmd_verify(_Args(
        file=str(src), manifest_out=str(mout), key_path=str(tmp_path / "signing.key"),
        materiality_against=str(prior),
    ))
    assert rc == 0
    doc = json.loads((tmp_path / "materiality.json").read_text())
    assert doc["verdict"] == "material" and doc["cost_delta_pct"] is None
    build_dossier(src, manifest=mout, output=tmp_path / "out")
    assert _run_verifier(tmp_path / "out").returncode == 0


def test_indeterminate_keeps_existing_evidence(tmp_path):
    prior, src = _prior_and_current(tmp_path)
    mout = tmp_path / "source.manifest.json"
    key = tmp_path / "signing.key"
    args = _Args(file=str(src), manifest_out=str(mout), key_path=str(key),
                 materiality_against=str(prior))
    assert cmd_verify(args) == 0
    existing = {p: p.read_bytes() for p in (mout, key, tmp_path / "materiality.json")}
    prior.write_text(prior.read_text().replace("claude-haiku-4-5", "missing-model"))
    assert cmd_verify(args) == 1
    assert all(p.read_bytes() == data for p, data in existing.items())
