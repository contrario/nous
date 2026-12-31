#!/usr/bin/env python3
"""
NOUS atomic release pipeline.

One command. Runs the full Appendix A ritual end-to-end with hard gates
between phases. Refuses to upload if any check fails. Designed to make
a Session-57-class incident structurally impossible.

Usage:
    python3 scripts/release.py --check         # dry-run, no upload
    python3 scripts/release.py --build         # gates + build (CI uploads via Trusted Publisher)
    # publish: git tag vX.Y.Z && git push; CI release.yml does the upload

Phases (as main() actually runs them; __s235_p6_release_docstring_v1__):
    0.  Pre-flight: working tree clean, on main, tag for current version
        does not already exist.
    1.  Grammar sync: scripts/sync_grammar.py + tests/test_grammar_sync.py.
    2.  Test floor: pytest must pass at PYTEST_FLOOR.
    3.  Regression: regression_harness.py verify == 0 diffs.
    4.  Version consistency: tests/test_version_consistency.py == 6/6.
    5.  Pyflakes: 0 undefined names over PYFLAKES_TARGETS.
    5b. Claim boundary: scripts/claim_lint.py == 0 violations.   GATE
    5c. Verifier registry coverage: the version is in the registry.   GATE
    5d. Sidecar integrity: scripts/sidecar_lint.py == 0 violations.   GATE
    6.  Build: rm -rf build/ dist/ *.egg-info/ then python -m build.
    7.  Wheel content gate: _version.py + nous.lark + grammar_data.py +
        all templates + METADATA Version=X.Y.Z.
    8.  Clean-venv install: pip install <local-wheel>[smt] in a fresh venv.
    9.  UX smoke: templates extract, compile and verify on the smoke
        template, then the README quick start on the installed wheel
        (scripts/check_quickstart.py); each must exit 0.
    9b. SLSA provenance (build leg), unless --no-provenance.

Any failure aborts BEFORE build. No partial PyPI publish.

Publishing is CI-only: .github/workflows/release.yml, PyPI Trusted Publishing
over OIDC, pausing at the 'pypi' environment approval gate. twine is RETIRED
and --upload refuses; run it to print the canonical release ceremony.

POST-PUBLISH, and deliberately NOT a phase:

    python3 scripts/cold_audit.py X.Y.Z

Runs the published auditor procedure (docs/VERIFYING_A_RELEASE.md) from a fresh
empty directory against public URLs only. It CANNOT be a phase: at release time
the release VSA is not minted and the wheel is not on PyPI, so a release-time
cold audit could only pass by constructing its own input -- which is the exact
defect it exists to catch. A phase that can never run is a lie.

# __cc_release_script_v1__
# __session70_phase5b_step10_release_prep_v1__
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import hashlib  # __s159_u2_provenance_imports_v1__
import json
import uuid
from datetime import datetime, timezone
import tempfile
import zipfile
import gzip  # __s485_sdist_normalize_v1__
import io
import tarfile
from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parent.parent  # __s162_p1_portable_repo_root_v1__
DIST_DIR: Path = REPO_ROOT / "dist"
TWINE_VENV: Path = Path("/tmp/upload_venv")
TEST_VENV: Path = Path("/tmp/release_test_venv")
PYTEST_FLOOR: int = 6683  # __s526_floor_6683_ci_portable__  # __s525_floor_6580_ci_portable__  # __s524_floor_6523_ci_portable__  # __s523_floor_6356_ci_portable__  # __s522_floor_5976_ci_portable__  # __s520_floor_5725_ci_portable__  # __s516_floor_5715_ci_portable__  # __s510_floor_5674_ci_portable__  # __s500_floor_5520_ci_portable__  # __s485_floor_5435_ci_portable__  # __s481_floor_5347_ci_portable__  # __s431_floor_3912_ci_portable__  # __s405_floor_3633_ci_portable__  # __s402_floor_3498_ci_portable__  # __s389_floor_3444_ci_portable__  # __s382_floor_3381_ci_portable__  # __s378_floor_3369_ci_portable__  # __s369_floor_3133_ci_portable__  # __s367_floor_3124_ci_portable__  # __s366_floor_3095_ci_portable__  # __s365_floor_3071_ci_portable__  # __s364_floor_3034_ci_portable__  # __s363_floor_2985_ci_portable__  # __s361_floor_2965_ci_portable__  # __s360_floor_2958_ci_portable__  # __s358_floor_2937_ci_portable__  # __s357_floor_2907_ci_portable__  # __s259_floor_2722_ci_portable__  # __s256_floor_2716_ci_portable__  # __s245_floor_2580_ci_portable__  # __s237_floor_2578_ci_portable__  # __s236_floor_2558_ci_portable__  # __s233_floor_2519_ci_portable__  # __s228_floor_2507_ci_portable__  # __s221_floor_2487_ci_portable__  # __s216_floor_2444_ci_portable__  # __s211_floor_2422_ci_portable__  # __s202_floor_2363_ci_portable__  # __s192_pce_floor_2327_ci_portable__  # __s183_continuity_floor_2211_ci_portable__  # __s181_attribution_reach_floor_2200_ci_portable__  # __s180_p5_checkpoint_verify_cli_floor_2190_ci_portable__  # __s179_p5_cosign_floor_2181_ci_portable__  # __s178_p3_checkpoint_leg_floor_2176_ci_portable__  # __s177_p2_continuity_cli_floor_2169__  # __s176_p2_continuity_floor_2154__  # __s175_p1b_floor_2126_ci_portable__  # __s175_g2_floor_2127__  # __s172_p2_floor_2125__  # __s172_p0b1_floor_2118__  # __s172_p0a_floor_2114__  # __s171_leg6c_floor_2109__  # __s171_leg4e_floor_2105__  # __s171_leg3_floor_2099__  # __s170_leg8_floor_2084__  # __s167_p3_floor_2052__  # __s166_floor_2045_ci_portable__  # __s166_floor_2046__  # __s163_floor_2019__  # __s163_floor_2020__  # __s159_u_floor_2003__  # __s158_u_floor_1981__  # __s157_u6_floor_1972__  # __s156_u6_floor_1930__  # __s155_u6_floor_1908__  # __s154_u4b_floor_1884__  # __s153_u2_6_floor_1862__  # __s152_u5_floor_1832__  # __s151_u5_floor_1817__  # __s151_u1_floor_1809__  # __s150_release_v5_49_0_floor__  # __s149_release_v5_48_0_floor__  # __s148_release_v5_47_0_floor__  # __s147_release_v5_46_0_floor__  # __s146_release_v5_45_0_floor__  # __s145_attestation_receipt_floor_v1__  # __s144_witnessed_run_trust_floor_v1__  # __s143_gated_kind_converse_floor_v1__  # __s142_release_v5_42_0_floor__  # __s141_release_v5_41_0_floor__  # __s140_release_v5_40_0_floor__  # __s138_release_v5_39_0_floor__  # __s135_release_v5_38_0_floor__  # __s134_release_v5_37_0_floor__  # __s132_release_v5_36_0_floor__  # __s127_release_v5_35_0_floor__  # __s126_release_v5_34_0_floor__  # __s125_release_v5_33_0_floor__  # __s124_release_v5_32_0_floor__  # __s123_boundary_pin_floor_v1__  # __s122_release_v5_31_0__  # __s121_release_v5_30_0__  # __s120_release_v5_29_0__  # __s118_release_v5_28_0_floor__  # __s116_release_v5_27_0_floor__  # __s114_coverage_floor_v1__  # __s112_release_v5_26_0_floor__  # __s107_phase1_consult_floor_v1__  # __s106_memory_cli_floor_v1__  # __nous_n2b_floor_v1__  # __nous_run_shas_floor_v1__  # __nous_trace_recorder_floor_v1__  # __phase2_stage8_at_most_floor_v1__  # __phase2_stage7b_leads_to_floor_v1__  # __phase2_stage7a_never_after_floor_v1__  # __phase2_decouple_floor_v1__  # __phase2_stage1_skeleton_floor_v1__  # __session98_release_floor_stage1_anchored_v1__  # __session98_release_floor_stage2_v1__  # __session98_release_floor_stage1_v1__  # __session98_release_floor_v1__  # __session97_release_floor_v1__  # __session96_release_floor_v1__  # __session95_release_v5_12_0_floor_v1__  # __session93_release_v5_11_0_floor_v1__  # __session86_release_v5_8_1_floor_v1__  # __session86_release_v5_8_0_floor_v1__  # __session86_release_v5_7_1_floor_v1__  # __session85_release_v5_7_0_floor_v1__  # __session77_release_v5_2_0_release_script__  # __diff_side_provenance_v1__  # __cost_cap_floor_bump_v1__ + __cost_cap_phase3a_floor_v1__ + __cost_cap_phase3b_floor_v1__ + __cost_cap_phase3c_floor_v1__ + __cost_cap_phase4_floor_v1__  # __session69_smt_currency_consistency_floor_v1__  # __phase5b_floor_v1__  # __session80_release_v5_3_0_release_script__  # __nous_aetherproof_release_530_packaging_v1__  # __session81_release_v5_4_0_release_script__  # __session82_release_v5_5_0_release_script__  # __session88_release_v5_9_0_floor_v1__  # __phase2_stage2_events_floor_v1__  # __phase2_stage3_seq_floor_v1__  # __phase2_stage4_seq_floor_v1__  # __phase2_stage5_seq_floor_v1__  # __phase2_stage5b_floor_v1__  # __phase2_stage6_floor_v1__
TEMPLATE_FOR_SMOKE: str = "sycophancy_guard"
_ALLOW_EXISTING_TAG: bool = False  # __NERVE_DISPATCH_RELEASE_ALLOW_EXISTING_TAG_v1__
# SCOPE IS A MEASURED CLAIM, NOT A DEFAULT.  __s258_pyflakes_scope_v1__
# The loop in phase_pyflakes matches the bare substring "undefined name"
# and has no concept of a false positive, so widening this tuple is not
# free: one benign hit aborts the release at phase 5.
# Measured 2026-07-24 at HEAD 5dc767b over every module the wheel ships
# (143 declared in pyproject.toml py-modules, 143 present on disk):
# 13 undefined-name lines in 3 files, each adjudicated a false positive.
#   manifest.py x3, run_identity.py x3 -- PEP 563 annotations under
#     "from __future__ import annotations"; the runtime binding exists
#     (manifest.py imports RekorAnchor as _RekorAnchor at the call site).
#   conformance.py x7 -- string arguments inside typing.Literal[...],
#     located by column: they are values, not names.
# Do not trust that count. Re-measure: run pyflakes over every py-modules
# entry and filter for "undefined name".
# REVISIT: when those 3 files are pyflakes-clean, DERIVE this tuple from
# py-modules instead of listing it (axiom 1), which also gives every new
# module pyflakes coverage without a second registration (Rule 9).
PYFLAKES_TARGETS: tuple[str, ...] = (
    "nous_api_server.py",
    "nous_api.py",
    "cli.py",
    "nous_runtime.py",
    "parser.py",
    "validator.py",
    "codegen.py",
)


class ReleaseError(RuntimeError):
    """Hard failure that must abort the pipeline."""


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    print(f"  $ {' '.join(cmd)}")
    # Force all child Python processes (incl. temp-venv wheels of any
    # version) to skip bytecode caching, preventing /tmp/__pycache__
    # .pyc orphans from conformance/verify subprocesses.
    _env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=False,
        env=_env,
    )
    if check and result.returncode != 0:
        print(f"    stdout: {result.stdout[-500:]}")
        print(f"    stderr: {result.stderr[-500:]}")
        raise ReleaseError(f"command failed: {' '.join(cmd)} (exit {result.returncode})")
    return result


def phase_preflight() -> str:
    print("\n[0/9] PRE-FLIGHT")

    sys.path.insert(0, str(REPO_ROOT))
    try:
        import _version  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ReleaseError(f"_version.py not importable: {exc}") from exc
    finally:
        sys.path.pop(0)
    version: str = _version.__version__
    print(f"  current _version.__version__ = {version}")

    status = run(["git", "status", "--porcelain"], cwd=REPO_ROOT, check=False)
    if status.returncode != 0:  # __s319_a1_preflight_status_exit_state_v1__
        for line in (status.stdout + status.stderr).splitlines():
            print(f"  {line}")
        raise ReleaseError(
            "the working-tree check did not complete; a clean tree and a "
            "failed git are the same bytes on stdout"
        )
    dirty = [
        line for line in status.stdout.splitlines()
        if line and not line.endswith(".bak") and "noesis_lattice" not in line
    ]
    if dirty:
        print("  WARN: working tree has changes:")
        for line in dirty[:10]:
            print(f"    {line}")
        raise ReleaseError("working tree not clean — commit or stash first")

    tag_name: str = f"v{version}"
    tag_check = run(["git", "tag", "-l", tag_name], cwd=REPO_ROOT, check=False)
    if tag_check.returncode != 0:  # __s319_a2_preflight_tag_exit_state_v1__
        for line in (tag_check.stdout + tag_check.stderr).splitlines():
            print(f"  {line}")
        raise ReleaseError(
            "the tag lookup did not complete; an absent tag and a failed "
            "git are the same bytes on stdout"
        )
    if tag_check.stdout.strip() == tag_name:
        # __NERVE_DISPATCH_RELEASE_ALLOW_EXISTING_TAG_v1__
        if not _ALLOW_EXISTING_TAG:
            raise ReleaseError(
                f"tag {tag_name} already exists — bump _version.py first "
                "(or pass --allow-existing-tag for re-publish)"
            )
        head = run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT).stdout.strip()
        tag_sha = run(
            ["git", "rev-list", "-n", "1", tag_name], cwd=REPO_ROOT,
        ).stdout.strip()
        if head != tag_sha:
            raise ReleaseError(
                f"--allow-existing-tag set but HEAD ({head[:8]}) does not "
                f"match tag {tag_name} ({tag_sha[:8]}) — refusing to publish "
                "a different commit under the same tag"
            )
        print(f"  OK: tag {tag_name} matches HEAD; re-publish allowed")
    else:
        print(f"  OK: clean tree, tag {tag_name} not yet present")
    return version


def phase_grammar_sync() -> None:
    print("\n[1/10] GRAMMAR SYNC")
    run(["python3", "scripts/sync_grammar.py"], cwd=REPO_ROOT)
    run(["python3", "-m", "pytest", "tests/test_grammar_sync.py", "-q"], cwd=REPO_ROOT)
    print("  OK")


def phase_pytest(skip: bool = False) -> None:
    print("\n[2/10] PYTEST FLOOR")
    if skip:
        print("  SKIP (--skip-tests)")
        return
    result = run(
        ["python3", "-m", "pytest", "tests/", "-q", "--tb=no"],
        cwd=REPO_ROOT,
        check=False,
    )
    if result.returncode != 0:  # __s316_p1_pytest_exit_state_v1__
        for line in (result.stdout + result.stderr).splitlines():
            print(f"  {line}")
        raise ReleaseError(
            f"pytest exited {result.returncode}; the exit state is "
            "not zero, so the pass count in the summary cannot be "
            "read as a green suite"
        )
    last_lines: str = result.stdout.strip().splitlines()[-3:] if result.stdout else []
    print("  pytest tail:")
    for line in last_lines:
        print(f"    {line}")
    summary: str = " ".join(last_lines)
    if "passed" not in summary:
        raise ReleaseError(f"pytest summary did not report any passes: {summary!r}")
    import re
    m = re.search(r"(\d+) passed", summary)
    n_passed: int = int(m.group(1)) if m else 0
    if n_passed < PYTEST_FLOOR:
        raise ReleaseError(f"pytest passed={n_passed} below floor {PYTEST_FLOOR}")
    print(f"  OK: {n_passed} >= {PYTEST_FLOOR}")


def phase_regression() -> None:
    print("\n[3/10] REGRESSION")
    result = run(["python3", "regression_harness.py", "verify"], cwd=REPO_ROOT)
    if "RESULT: OK" not in result.stdout:
        raise ReleaseError(f"regression failed:\n{result.stdout[-500:]}")
    print("  OK: 0 diffs")


def phase_version_consistency() -> None:
    print("\n[4/10] VERSION CONSISTENCY")
    run(
        ["python3", "-m", "pytest", "tests/test_version_consistency.py", "-q"],
        cwd=REPO_ROOT,
    )
    print("  OK")


def phase_pyflakes() -> None:
    print("\n[5/10] PYFLAKES (undefined names)")
    bad: list[str] = []
    for target in PYFLAKES_TARGETS:
        path: Path = REPO_ROOT / target
        if not path.is_file():
            raise ReleaseError(f"pyflakes target missing: {target}")
        result = subprocess.run(
            ["python3", "-m", "pyflakes", str(path)],  # __s163_p5_pyflakes_m_v1__
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0 and not result.stdout.strip():  # __s317_p2_pyflakes_exit_state_v1__
            for line in (result.stdout + result.stderr).splitlines():
                print(f"  {line}")
            raise ReleaseError(
                f"pyflakes did not analyse {target}: exit "
                f"{result.returncode} with nothing on stdout. What "
                "was detected is that the file was not analysed; the "
                "exit state does not distinguish the causes, so none "
                "is named"
            )
        for line in (result.stdout + result.stderr).splitlines():
            if "undefined name" in line:
                bad.append(line)
    if bad:
        for line in bad:
            print(f"  {line}")
        raise ReleaseError(f"{len(bad)} undefined name(s) in production sources")
    print(f"  OK: {len(PYFLAKES_TARGETS)} files clean")


def phase_claim_lint() -> None:  # __s232_p2_claim_lint_phase_v1__
    """Gate the declared claim-boundary convention.

    NECESSARY, NOT SUFFICIENT. A green result EVIDENCES conformance to the
    convention declared in claims.toml. It PROVES nothing about the tree: the
    tool cannot see a claim-class error carrying no forbidden object (blind
    spot 2), a claim inside a JS data literal (3), or a false fix marker (6).
    All three are documented at full strength in docs/CLAIM_LINT.md, and all
    three have produced real violations that only hand adjudication caught. A
    gate that manufactures confidence is worse than no gate.

    __s485_release_lint_commit_v1__ (FG-S481-J): the gate reads the commit,
    not the working tree. HEAD's commit is exported with git archive and the
    export's own scripts/claim_lint.py and claims.toml run over it, --anchor
    the commit, so a file that no commit holds neither moves the count nor
    refuses a release; a violation a commit holds still refuses it.
    """
    print("\n[5b/10] CLAIM BOUNDARY")
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    commit = head.stdout.strip()
    if head.returncode != 0 or len(commit) != 40:
        raise ReleaseError(
            "the commit to lint could not be named: git rev-parse HEAD "
            f"exit {head.returncode}"
        )
    with tempfile.TemporaryDirectory(prefix="nous-claim-lint-") as td:
        tar_path = os.path.join(td, "commit.tar")
        tree = os.path.join(td, "tree")
        arch = subprocess.run(
            ["git", "archive", "--format=tar", "-o", tar_path, commit],
            cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        )
        if arch.returncode != 0:
            raise ReleaseError(
                f"git archive of {commit[:12]} failed: exit {arch.returncode}"
            )
        os.mkdir(tree)
        with tarfile.open(tar_path) as tf:
            tf.extractall(tree, filter="data")
        result = subprocess.run(
            [
                "python3", "-B", os.path.join(tree, "scripts", "claim_lint.py"),
                "--config", os.path.join(tree, "claims.toml"),
                "--root", tree,
                "--anchor", commit,
            ],
            cwd=tree,
            capture_output=True,
            text=True,
            check=False,
        )
    if result.returncode != 0:
        for line in (result.stdout + result.stderr).splitlines():
            print(f"  {line}")
        raise ReleaseError(
            "claim-boundary violations present; the honest boundary is not "
            "negotiable for a release"
        )
    for line in result.stdout.splitlines():
        if line.startswith(("anchor:", "scanned:")):
            print(f"  {line}")
    print(
        "  OK: 0 violations (EVIDENCES convention conformance; the tree is "
        "NOT thereby proven free of overclaims)"
    )


def phase_sidecar_integrity() -> None:  # __s233_p3_sidecar_phase_v1__
    """Gate every published .sha256 sidecar against the file beside it.

    NECESSARY, NOT SUFFICIENT. A green result EVIDENCES that an auditor
    running sha256sum -c on any published sidecar gets a truthful answer. It
    PROVES nothing about whether the shipped bytes are correct: a consistent
    sidecar over tampered content is still consistent. Content is bound to an
    identity by the Ed25519 signature and the transparency-log anchor, never
    by a sidecar.

    This gate exists because the published verifier-registry.json.sha256
    carried the digest of the registry from eighteen releases earlier, in
    bare-hex form. The format defect made sha256sum -c refuse the file before
    it could report the digest mismatch. Nothing wrote that sidecar and
    nothing checked it, so the release that re-minted the registry shipped an
    artifact accusing itself of tampering. A mechanism nothing forces rots.

    Repo mirror only, so it is CI-portable. Deploy skew against the served
    tree is out of scope and stays with the mirror-snapshot discipline.
    """
    print("\n[5d/10] SIDECAR INTEGRITY")
    result = subprocess.run(
        [
            "python3", "scripts/sidecar_lint.py",
            "--root", "website",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        for line in (result.stdout + result.stderr).splitlines():
            print(f"  {line}")
        raise ReleaseError(
            "a published .sha256 sidecar does not describe the file beside "
            "it; an auditor verifying this release would be told it is "
            "tampered"
        )
    for line in result.stdout.splitlines():
        if line.startswith("scanned:"):
            print(f"  OK: {line}, 0 violations (EVIDENCES sidecar/file "
                  "agreement; the bytes are NOT thereby proven correct)")
            break


REGISTRY_GATE_SINCE: tuple[int, int, int] = (5, 75, 0)  # __s232_p2_registry_since_v1__

REGISTRY_PATH: Path = (
    REPO_ROOT / "website" / ".well-known" / "nous" / "verifier-registry.json"
)


def phase_registry_coverage(version: str) -> None:  # __s232_p2_registry_phase_v1__
    """REFUSE a release the published verifier-digest registry does not cover.

    The registry closes the trusting-trust gap ACROSS versions: an auditor
    holding a dossier emitted by version X confirms the shipped verifier
    against a signed, publicly-logged allowlist instead of against the
    verifier itself. That branch is unreachable for any version the registry
    does not name -- and it was unreachable for eighteen releases, because the
    mint was an operator step that nothing forced.

    This phase forces it. It does NOT mint: that needs a persistent key and a
    Rekor write, and an irreversible action is never chained inside a
    pipeline. It does NOT re-verify the registry signature or anchor: that is
    the offline verifier's job, and duplicating it here would add a second
    trust root. It answers exactly one question, offline, with no network and
    no key -- does the published registry carry THIS version's verifier
    digests?

    EVIDENCES coverage. Proves nothing.
    """
    print("\n[5c/10] VERIFIER REGISTRY COVERAGE")

    parts = version.split(".")
    try:
        as_tuple = (int(parts[0]), int(parts[1]), int(parts[2]))
    except (IndexError, ValueError) as exc:
        raise ReleaseError(f"unparseable version {version!r}: {exc}") from exc

    if as_tuple < REGISTRY_GATE_SINCE:
        print(
            f"  WAIVED: {version} predates this gate "
            f"({'.'.join(str(n) for n in REGISTRY_GATE_SINCE)}); history is "
            "not retro-minted"
        )
        return

    if not REGISTRY_PATH.is_file():
        raise ReleaseError(
            f"published registry not found at {REGISTRY_PATH}; mint it with "
            "scripts/publish_verifier_registry.py before releasing"
        )

    sys.path.insert(0, str(REPO_ROOT))
    try:
        import ndec  # type: ignore[import-not-found]

        live: dict[str, str] = dict(ndec.canonical_verifier_digests())
    except ImportError as exc:
        raise ReleaseError(f"ndec not importable: {exc}") from exc
    finally:
        sys.path.pop(0)

    if not live:
        raise ReleaseError(
            "ndec.canonical_verifier_digests() returned no templates"
        )

    try:
        doc = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ReleaseError(f"registry unreadable: {exc}") from exc

    entries = doc.get("entries")
    if not isinstance(entries, list):
        raise ReleaseError("registry carries no entries list")

    covered: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("nous_version") != version:
            continue
        name = entry.get("template_name")
        sha = entry.get("template_sha256")
        if isinstance(name, str) and isinstance(sha, str):
            covered[name] = sha

    missing: list[str] = []
    wrong: list[str] = []
    for name, sha in sorted(live.items()):
        if name not in covered:
            missing.append(name)
        elif covered[name] != sha:
            wrong.append(
                f"{name}: registry {covered[name][:12]}... != live {sha[:12]}..."
            )

    if missing or wrong:
        for name in missing:
            print(f"  MISSING  {name} (no entry for nous_version={version})")
        for line in wrong:
            print(f"  MISMATCH {line}")
        raise ReleaseError(
            f"the published verifier registry does not cover {version}: "
            f"{len(missing)} missing, {len(wrong)} mismatched, of {len(live)} "
            "templates. The cross-version trusting-trust branch would be "
            "unreachable for every dossier this release emits. Mint the "
            "registry (build --key <registry key> --vsa-key <vsa key> --merge "
            "<published registry> --output <new>), anchor it as its own "
            "irreversible step, deploy it to /var/www and the website/ "
            "mirror, then re-run this gate. See "
            "scripts/publish_verifier_registry.py"
        )

    print(f"  OK: all {len(live)} verifier digests covered for {version}")


def sdist_content_digest(path: Path) -> str:
    """sha256 over the sorted lines (name, type, sha256 of bytes) of the
    sdist's members: its identity across hosts, whatever its archive
    metadata or the deflate library that wrote it (S485 SD1).
    __s485_sdist_normalize_v1__"""
    raw = gzip.decompress(Path(path).read_bytes())
    lines = []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tf:
        for m in tf.getmembers():
            data = tf.extractfile(m).read() if m.isfile() else b""
            lines.append("%s\0%s\0%s\n" % (m.name, m.type.decode("ascii", "replace"),
                                           hashlib.sha256(data).hexdigest()))
    return hashlib.sha256("".join(sorted(lines)).encode("utf-8")).hexdigest()


def normalize_sdist(path: Path, epoch: int) -> str:
    """Re-pack the sdist so that its bytes depend only on its members, the
    epoch and the deflate library (FG-S481-L): names sorted, mtime the
    epoch, uid and gid 0, uname and gname empty, modes 0o644 or 0o755,
    PAX, gzip MTIME the epoch and no file name. Refuses, writing nothing,
    a member that is not a regular file or a directory, a duplicate name,
    or an absolute name or one with a .. part. Writes a temp file beside
    the sdist, checks its content digest equals the input's, then
    replaces the sdist. Returns that digest."""
    path = Path(path)
    before = sdist_content_digest(path)
    out = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(gzip.decompress(path.read_bytes())), mode="r:") as tin:
        ms = tin.getmembers()
        names = [m.name for m in ms]
        if len(set(names)) != len(names):
            raise ReleaseError("sdist: duplicate member names")
        for m in ms:
            if not (m.isfile() or m.isdir()):
                raise ReleaseError(f"sdist: member {m.name!r} is not a file or a directory")
            if m.name.startswith("/") or ".." in m.name.split("/"):
                raise ReleaseError(f"sdist: member name {m.name!r} is not relative")
        with tarfile.open(fileobj=out, mode="w:", format=tarfile.PAX_FORMAT) as tout:
            for m in sorted(ms, key=lambda x: x.name):
                n = tarfile.TarInfo(m.name)
                n.type = m.type
                n.size = m.size if m.isfile() else 0
                n.mtime = epoch
                n.uid = n.gid = 0
                n.uname = n.gname = ""
                n.mode = 0o755 if (m.isdir() or m.mode & 0o111) else 0o644
                tout.addfile(n, tin.extractfile(m) if m.isfile() else None)
    gz = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=gz, compresslevel=9, mtime=epoch) as g:
        g.write(out.getvalue())
    fd, tmp = tempfile.mkstemp(prefix=".sdist-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(gz.getvalue())
        os.chmod(tmp, 0o644)
        after = sdist_content_digest(Path(tmp))
        if after != before:
            raise ReleaseError("sdist: the normalization changed its content")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return after


def build_epoch() -> tuple[int, str]:
    """SOURCE_DATE_EPOCH when set and made of ASCII digits, else the HEAD
    commit's time in REPO_ROOT."""
    v = os.environ.get("SOURCE_DATE_EPOCH", "")
    if v.isascii() and v.isdigit():
        return int(v), "SOURCE_DATE_EPOCH"
    r = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "-1", "--format=%ct", "HEAD"],
                       capture_output=True, text=True, check=False)
    t = r.stdout.strip()
    if r.returncode == 0 and t.isascii() and t.isdigit():
        return int(t), "HEAD commit time"
    raise ReleaseError("no SOURCE_DATE_EPOCH and no HEAD commit time")


def phase_build() -> tuple[Path, Path]:
    print("\n[6/10] BUILD")
    for d in (REPO_ROOT / "build", DIST_DIR):
        if d.exists():
            shutil.rmtree(d)
    for egg in REPO_ROOT.glob("*.egg-info"):
        shutil.rmtree(egg)
    run(["python3", "-m", "build"], cwd=REPO_ROOT)
    whl = list(DIST_DIR.glob("nous_lang-*-py3-none-any.whl"))
    sdist = list(DIST_DIR.glob("nous_lang-*.tar.gz"))
    if len(whl) != 1 or len(sdist) != 1:
        raise ReleaseError(f"expected 1 wheel + 1 sdist, got whl={whl} sdist={sdist}")
    print(f"  OK: {whl[0].name} + {sdist[0].name}")
    epoch, source = build_epoch()  # __s485_sdist_normalize_v1__
    digest = normalize_sdist(sdist[0], epoch)
    print(f"  OK: sdist normalized, epoch {epoch} ({source}), content {digest[:16]}")
    print(f"  SDIST_CONTENT_DIGEST {digest}")
    return whl[0], sdist[0]


def _check_wheel_sources(archive: zipfile.ZipFile) -> None:
    templates = list((REPO_ROOT / "templates").glob("*.nous"))
    packages = list((REPO_ROOT / "stdlib").glob("*/main.nous"))
    if len(templates) != 12 or len(packages) != 5:
        raise ReleaseError("expected 12 templates and 5 standard library packages in source")
    paths = templates + packages + [p.with_name("nous.toml") for p in packages]
    expected = {p.relative_to(REPO_ROOT).as_posix(): p for p in paths}
    actual = [n for n in archive.namelist()
              if n.endswith(".nous") or (n.startswith("stdlib/") and n.endswith("/nous.toml"))]
    if sorted(actual) != sorted(expected):
        raise ReleaseError(
            f"wheel source inventory differs: missing={sorted(expected.keys() - set(actual))}, "
            f"extra={sorted(set(actual) - expected.keys())}, duplicates={len(actual) - len(set(actual))}"
        )
    for name, path in expected.items():
        if not path.is_file() or archive.read(name) != path.read_bytes():
            raise ReleaseError(f"wheel source differs from checkout: {name}")


def phase_wheel_gate(whl: Path, version: str) -> None:
    print("\n[7/10] WHEEL CONTENT GATE")
    required: list[str] = ["_version.py", "nous.lark", "grammar_data.py",
                            "skill_md.py", "dossier_spec.py",
                            "cli_dossier_spec.py",
                            "skill_export.py", "cli_skill_export.py",
                                "rekor_anchor.py",
                                "rekor_signing_config.py",  # __session86_rekor_signing_config_wheelgate_v1__
                                "rekor_entry.py",  # __session87_rekor_entry_wheelgate_v1__
                                "rekor_checkpoint.py",  # __session87_rekor_checkpoint_wheelgate_v1__
                                "rekor_verify_v2.py",  # __session87_rekor_verify_v2_wheelgate_v1__
                                "offline_verifier_builder.py",  # __session90_offline_verifier_builder_wheelgate_v1__
                                "rekor_anchor_v2.py",  # __session92_rekor_anchor_v2_wheelgate_v1__
                                "pce_anchor.py",  # __s191_pce_anchor_wheelgate_v1__
                                "tsa_verify.py",  # __session92_tsa_verify_wheelgate_v1__
                                "tsa_client.py",  # __session92_tsa_client_wheelgate_v1__
                                "nous_trace.py",  # __session96_trace_wheelgate_v1__
                                "conformance.py",  # __session96_conformance_wheelgate_v1__
                                "conformance_verifier.py",  # __nous_conformance_verifier_wheelgate_v1__
                                "cli_conformance.py",  # __session96_cli_conformance_wheelgate_v1__
                                "trace_recorder.py",  # __nous_trace_recorder_wheelgate_v1__
                                "run_shas.py",  # __nous_run_shas_wheelgate_v1__
                                "cost_farkas.py",  # __s168_cost_farkas_wheelgate_v1__
                                "run_identity.py",  # __s107_run_identity_wheelgate_v1__
                                "cli_verify_sequence.py",
                                "cli_verify_coverage.py",  # __s114_coverage_wheelgate_v1__
                                "cli_verify_cost.py",  # __s170_leg6a_verify_cost_wheelgate_v1__
                                "policy_coverage.py",  # __s114_policy_coverage_wheelgate_v1__
                                "coverage_farkas.py",  # __s115_farkas_v1__
                                "coverage_minilang.py",  # __s124_minilang_wheelgate_v1__
                                "attest_apr.py",  # __s145_u1_attest_apr_wheelgate_v1__
                                "keccak_lite.py",  # __s146_u1_keccak_lite_wheelgate_v1__
                                "ndec.py",  # __s147_u1_ndec_wheelgate_v1__
                                "cli_ndec.py",  # __s147_u3_cli_ndec_wheelgate_v1__
                                "verifier_registry.py",  # __s148_u1_verifier_registry_wheelgate_v1__
                                "glm_manifest.py",  # __s150_u1_glm_manifest_wheelgate_v1__
                                "decision_ledger.py",  # __s152_u1_decision_ledger_wheelgate_v1__
                                "vsa.py",  # __s157_u1_vsa_wheelgate_v1__
                                "vsa_verifier.py",  # __s157_u2_vsa_verifier_wheelgate_v1__
                                "cli_vsa.py",  # __s157_u3_cli_vsa_wheelgate_v1__
                                "cli_verify_release.py",  # __s167_p2_cli_verify_release_wheelgate_v1__
                                "release_index.py",  # __s502_release_index_wheelgate_v1__
                                "compiled_trace.py",
                                "trace_anchor.py",
                                "memory_entry.py",
                                "memory_keyring.py",
                                "memory_store.py",
                                "memory_index.py",
                                "remedy_proof.py",  # __s112_release_v5_26_0_wheelgate__
                                "build_run_remedy.py",
                                "provenance.py",  # __s159_u1_provenance_wheelgate_v1__
                                "provenance_verifier.py",  # __s160_u2_provenance_verifier_wheelgate_v1__
                                "build_vsa.py",  # __s164_p3_u2_build_vsa_wheelgate_v1__
                                "rekor_v2_offline.py",  # __s166_p2_rekor_v2_offline_wheelgate_v1__
                                "mint_release_vsa.py",  # __s172_p0a_mint_release_vsa_wheelgate_v1__
                                "continuity_ledger.py",  # __s176_p1_continuity_ledger_wheelgate_v1__
                                "continuity_verifier.py",  # __s177_p1_continuity_verifier_wheelgate_v1__
                                "cli_continuity.py",  # __s177_p1_cli_continuity_wheelgate_v1__
                                "continuity_checkpoint.py",  # __s178_p1_continuity_checkpoint_wheelgate_v1__
                                "continuity_cosign.py",  # __s179_p1_continuity_cosign_wheelgate_v1__
                                "envelope.py",  # __s190_pce_envelope_wheelgate_v1__
                                "envelope_ledger.py",  # __s193_envelope_ledger_wheelgate_v1__
                                "envelope_witness.py",  # __s194_envelope_witness_wheelgate_v1__
                                "envelope_witness_producer.py",  # __s196_incd_envelope_witness_producer_wheelgate_v1__
                                "closure_ledger.py",  # __s205_closure_ledger_wheelgate_v1__
                                "closure_attestation.py",  # __s206_closure_attestation_wheelgate_v1__
                                "closure_witness.py",  # __s207_closure_witness_wheelgate_v1__
                                "santander_adapter.py",  # __s215_santander_adapter_wheelgate_v1__
                                "guardrails_adapter.py",  # __s219_guardrails_adapter_wheelgate_v1__
                                "llm_guard_adapter.py",  # __s219_llm_guard_adapter_wheelgate_v1__
                                "trace_bridge.py",  # __s256_trace_bridge_wheelgate_v1__
                                "uds_signer_client.py",  # __s256_uds_signer_client_wheelgate_v1__
                                "annex_iv_map.py",  # __s135_annex_iv_map_wheelgate_v1__  # __s105_compiled_trace_wheelgate_v1__ __s105_trace_anchor_wheelgate_v1__ __s105_memory_entry_wheelgate_v1__ __s105_memory_keyring_wheelgate_v1__ __s105_memory_store_wheelgate_v1__ __s105_memory_index_wheelgate_v1__  # __phase2_stage6_wheelgate_v1__
                                "aevolver.py",  # __pkg001_s475_wheelgate_v1__
                                "nous_migrate_config.py",
                                "multiworld.py"]  # __s523_multiworld_wheelgate_v1__
    with zipfile.ZipFile(whl) as z:
        names = z.namelist()
        missing: list[str] = [r for r in required if not any(n.endswith(r) for n in names)]
        if missing:
            raise ReleaseError(f"wheel missing files: {missing}")
        _check_wheel_sources(z)
        meta_path: str = next(n for n in names if n.endswith("METADATA"))
        meta: str = z.read(meta_path).decode()
        expected: str = f"Version: {version}"
        if expected not in meta:
            raise ReleaseError(f"wheel METADATA missing {expected!r}")
        print(f"  OK: _version.py + nous.lark + grammar_data + 12 templates + 5 standard library packages + Version={version}")


def phase_install_smoke(whl: Path, version: str) -> None:
    print("\n[8/10] CLEAN-VENV INSTALL")
    if TEST_VENV.exists():
        shutil.rmtree(TEST_VENV)
    run(["python3", "-m", "venv", str(TEST_VENV)])
    run([str(TEST_VENV / "bin" / "pip"), "install", "--quiet", f"{whl}[smt]"])  # __s497_w1_smt_install_v1__
    pyexe = TEST_VENV / "bin" / "python3"
    check_script = (
        "import importlib.metadata, _version, cli, nous_api;"
        f"v='{version}';"
        "assert importlib.metadata.version('nous-lang')==v;"
        "assert _version.__version__==v;"
        "assert cli.VERSION==v;"
        "assert nous_api.VERSION==v;"
        "print('CONSISTENCY: PASS')"
    )
    with tempfile.TemporaryDirectory() as td:
        run([str(pyexe), "-c", check_script], cwd=Path(td))
    print("  OK")

    print("\n[9/10] UX SMOKE")
    nous_bin = TEST_VENV / "bin" / "nous"
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        run([str(nous_bin), "templates", "extract", TEMPLATE_FOR_SMOKE], cwd=td_path)
        nous_file: Path = td_path / f"{TEMPLATE_FOR_SMOKE}.nous"
        if not nous_file.exists():
            raise ReleaseError(f"extract did not produce {nous_file}")
        run([str(nous_bin), "compile", nous_file.name], cwd=td_path)
        py_file: Path = td_path / f"{TEMPLATE_FOR_SMOKE}.py"
        if not py_file.exists():
            raise ReleaseError(f"compile did not produce {py_file}")
        if py_file.stat().st_size < 500:
            raise ReleaseError(f"compiled output suspiciously small: {py_file.stat().st_size}b")
        run([str(nous_bin), "verify", nous_file.name], cwd=td_path)  # __session90_phase9_verify_smoke_v1__
    print(f"  OK: {TEMPLATE_FOR_SMOKE} extract + compile + verify = exit 0")
    run(["python3", str(REPO_ROOT / "scripts" / "check_quickstart.py"),  # __s497_w1_quickstart_gate_v1__
         "--nous", str(nous_bin), "--readme", str(REPO_ROOT / "README.md")])
    print("  OK: README quick start on the built wheel = exit 0")


# __s175_p1_upload_refused_v1__ phase_upload (twine token path) retired;
# publishing is CI-only via .github/workflows/release.yml (Trusted Publisher).


# __s159_u2_provenance_phase_v1__
PROVENANCE_REPO_URI: str = "https://github.com/contrario/nous"


def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def phase_provenance(
    whl: Path,
    sdist: Path,
    version: str,
    *,
    started_on: str,
    anchor: bool = False,
    out_dir: Path = DIST_DIR,
    key_path: Path | None = None,
    git_commit: str | None = None,
    invocation_id: str | None = None,
    finished_on: str | None = None,
    anchor_fn: object | None = None,
) -> Path:
    print("\n[9b/10] SLSA PROVENANCE (build leg)")
    import provenance

    if git_commit is None:
        git_commit = run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT).stdout.strip()
    if invocation_id is None:
        invocation_id = str(uuid.uuid4())
    if finished_on is None:
        finished_on = _now_utc()

    artifacts = [
        (whl.name, _file_sha256(whl)),
        (sdist.name, _file_sha256(sdist)),
    ]
    builder_versions = {"python": sys.version.split()[0]}
    for dep in ("build", "setuptools", "twine"):
        try:
            from importlib.metadata import version as _pkg_version

            builder_versions[dep] = _pkg_version(dep)
        except Exception:
            pass

    statement = provenance.build_provenance_statement(
        artifacts=artifacts,
        source_repo_uri=PROVENANCE_REPO_URI,
        git_commit=git_commit,
        version=version,
        ref="refs/tags/v" + version,
        started_on=started_on,
        finished_on=finished_on,
        invocation_id=invocation_id,
        build_script="scripts/release.py",
        builder_versions=builder_versions,
    )
    priv, pub, key_resolved = provenance.load_or_create_provenance_keypair(
        key_path
    )
    envelope = provenance.sign_provenance(statement, priv)

    out_dir.mkdir(parents=True, exist_ok=True)
    prov_path = out_dir / ("nous_lang-" + version + ".provenance.intoto.json")
    prov_path.write_text(
        json.dumps(envelope, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    keyid = provenance.provenance_keyid(pub)
    print("  OK: " + prov_path.name)
    print("      builder keyid " + keyid[:16] + "... (" + str(key_resolved) + ")")
    print("      subjects: " + ", ".join(a[0] for a in artifacts))

    if anchor:
        canonical = provenance.statement_canonical_bytes(statement)
        if anchor_fn is None:
            from rekor_anchor_v2 import anchor_manifest_to_rekor_v2 as anchor_fn
        try:
            entry = anchor_fn(canonical)
        except Exception as exc:
            raise ReleaseError("rekor anchor failed: " + repr(exc))
        sidecar = {
            "provider": "sigstore-rekor-v2",
            "rekor_api_version": getattr(entry, "rekor_api_version", None),
            "log_id": getattr(entry, "log_id", None),
            "log_index": getattr(entry, "log_index", None),
            "body_b64": getattr(entry, "body_b64", None),
            "checkpoint_envelope": getattr(entry, "checkpoint_envelope", None),
            "inclusion_proof_hashes": list(
                getattr(entry, "inclusion_proof_hashes", []) or []
            ),
            "provenance_canonical_sha256": hashlib.sha256(canonical).hexdigest(),
        }
        rekor_path = out_dir / (
            "nous_lang-" + version + ".provenance.rekor.json"
        )
        rekor_path.write_text(
            json.dumps(sidecar, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print("      anchored: log_index " + str(sidecar["log_index"]))
    return prov_path


def main() -> int:
    parser = argparse.ArgumentParser(description="NOUS atomic release pipeline")
    parser.add_argument("--check", action="store_true", help="dry-run through phase 4")
    parser.add_argument("--build", action="store_true", help="run through phase 8 (no upload)")
    parser.add_argument("--upload", action="store_true", help="RETIRED: refuses; publish is CI-only (Trusted Publisher)")
    parser.add_argument("--skip-tests", action="store_true", help="emergency: skip pytest floor")
    parser.add_argument(
        "--allow-existing-tag", action="store_true",
        help="permit re-publish when tag already exists at HEAD",
    )
    parser.add_argument(
        "--anchor", action="store_true",
        help="emit and Rekor-anchor SLSA provenance (network; opt-in)",
    )  # __s159_u2_provenance_arg_v1__
    parser.add_argument(
        "--no-provenance", action="store_true",
        help="build + wheel-gate + install-smoke WITHOUT emitting the "
             "operator-key provenance leg (CI builds; key stays offline)",
    )  # __s161_u4_no_provenance_arg_v1__
    args = parser.parse_args()
    global _ALLOW_EXISTING_TAG
    _ALLOW_EXISTING_TAG = bool(args.allow_existing_tag)

    if not (args.check or args.build or args.upload):
        parser.print_help()
        return 1

    if args.upload:  # __s175_p1_upload_refused_v1__
        print(
            "REFUSED: --upload (twine token path) is retired. Publishing is "
            "CI-only via .github/workflows/release.yml (PyPI Trusted Publisher, "
            "OIDC; PEP 740 publish + SLSA build attestations)."
        )
        print("Canonical release:")
        print("  1) gates:  python3 scripts/release.py --check")
        print("  2) tag:    git tag vX.Y.Z && git push origin vX.Y.Z")
        print("  3) approve the 'pypi' environment in GitHub Actions")
        print("  4) mint:   as root, from a root-owned copy staged from the tag, never the")  # __s485_root_guard_v1__
        print("             live tree: python3 -I -B <copy>/mint_release_vsa.py mint X.Y.Z --out /root/nous-vsa/X.Y.Z")  # __s485h_root_paths_v1__
        print("     (reversible; hashes the PUBLISHED PyPI artifacts, not a rebuild)")
        print("  5) anchor: python3 -I -B <copy>/mint_release_vsa.py anchor X.Y.Z --dir /root/nous-vsa/X.Y.Z \\")
        print("               --pins-dir /root/.local/share/nous/pins   [IRREVERSIBLE]")
        print("  6) publish: copy the bundle to BOTH")
        print("               /var/www/nous-lang.org/.well-known/nous/release-vsa/X.Y.Z/")
        print("               website/.well-known/nous/release-vsa/X.Y.Z/   then commit")
        print("  Steps 4-6 belong to THIS release, not to a later backfill. Minting")
        print("  inside the release ceremony is what keeps --backfill unnecessary and")
        print("  keeps _RELEASE_VSA_WAIVERS empty of vsa_backfill_pending entries.")
        print("  7) cold audit: python3 scripts/cold_audit.py X.Y.Z   [POST-PUBLISH]")
        print("     fresh temp dir, public URLs only -- the procedure a stranger runs.")
        print("     NOT a release phase: at release time the bundle is unminted and")
        print("     the wheel is not on PyPI. See docs/VERIFYING_A_RELEASE.md")  # __s235_p4_ceremony_cold_audit_v1__
        return 2

    try:
        version: str = phase_preflight()
        phase_grammar_sync()
        phase_pytest(skip=args.skip_tests)
        phase_regression()
        phase_version_consistency()
        phase_pyflakes()
        phase_claim_lint()  # __s232_p2_claim_lint_call_v1__
        phase_registry_coverage(version)  # __s232_p2_registry_call_v1__
        phase_sidecar_integrity()  # __s233_p3_sidecar_call_v1__

        if args.check:
            print(f"\n[CHECK] all gates green for v{version}; build/upload skipped")
            return 0

        prov_started = _now_utc()  # __s159_u2_provenance_started_v1__
        whl, sdist = phase_build()
        phase_wheel_gate(whl, version)
        phase_install_smoke(whl, version)
        if not args.no_provenance:  # __s161_u4_no_provenance_guard_v1__
            phase_provenance(
                whl, sdist, version, started_on=prov_started,
                anchor=bool(args.anchor),
            )  # __s159_u2_provenance_call_v1__
        else:
            print("\n[9b/10] SLSA PROVENANCE skipped (--no-provenance; "
                  "operator key not minted in this environment)")

        if args.build:
            print(f"\n[BUILD] artifacts ready: {whl.name} + {sdist.name}")
            print(f"        next: git tag v{version} && git push origin v{version}")
            print("        publish runs in CI via Trusted Publisher; approve "
                  "the 'pypi' environment to release")
            return 0

        raise ReleaseError(  # __s175_p1_upload_refused_v1__
            "unreachable: --upload is retired (refused before any phase runs)"
        )

    except ReleaseError as exc:
        print(f"\nABORT: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
# __session84_release_v5_6_0_version__
