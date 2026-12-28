"""NOUS Rekor v2 anchor verifier (in-package, offline).

Verifies a NOUS manifest's Rekor v2 transparency-log anchor block by
composing the leaf normalizer (rekor_entry) and the checkpoint + inclusion
verifier (rekor_checkpoint) with the Path-beta leaf-to-manifest ECDSA tie.

The anchor block is discriminated by an explicit ``rekor_api_version`` field
present only in v2 blocks; v1 blocks omit it. The reader treats absence as
v1, so v1 manifest bytes (and every historical v1 dossier signature) are
left byte-identical. Adding the discriminator to v1 would change those bytes
and invalidate all historical anchors, a hard regression.

verify_rekor_v2_anchor returns a RekorV2VerifyDetail with four independent
per-step booleans (leaf-to-manifest digest tie, leaf ECDSA signature,
checkpoint Ed25519 signature, RFC 6962 inclusion proof). Each step is
evaluated independently with no early exit, so an auditor inspecting a
failed v2 anchor sees exactly which of the four cryptographic links broke
rather than a single opaque false. The overall verdict (ok) is the
conjunction of the four; it is derived, not stored, so the four booleans
remain the single source of truth.
"""
from __future__ import annotations

import base64
import binascii
import hashlib

from conformance_verifier import loads  # __an_js_strict_v1__
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import load_der_public_key
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rekor_checkpoint import (
    CheckpointError,
    InclusionProofError,
    parse_checkpoint,
    rfc6962_leaf_hash,
    verify_checkpoint_ed25519,
    verify_inclusion_proof,
)
from rekor_entry import RekorEntryError, parse_rekor_leaf
from tsa_verify import Rfc3161Malformed, verify_rfc3161_timestamp

KNOWN_REKOR_V2_LOG_KEYS: dict[str, str] = {
    # __session90_rekor_v2_logkey_pin_v1__
    # Sigstore production Rekor v2 (tile-backed) log, sharded ~yearly;
    # raw Ed25519 public key from the mirrored Sigstore trusted_root.
    # The 2025 instance will be retired when a 2026 instance deploys;
    # add the new origin -> key here when that happens.
    "log2025-1.rekor.sigstore.dev": "t8rlp1knGwjfbcXAYPYAkn0XiLz1x8O4t0YkEhie244=",
}


class RekorV2Error(ValueError):
    """Base class for Rekor v2 anchor verification failures."""


class RekorV2AnchorMalformed(RekorV2Error):
    """The v2 anchor block is structurally invalid (precondition failure)."""


class RekorAnchorV2(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    rekor_api_version: int = Field(default=2)
    log_id: str = Field(min_length=1)
    log_index: int = Field(ge=0)
    body_b64: str = Field(min_length=1)
    checkpoint_envelope: str = Field(min_length=1)
    inclusion_proof_hashes: list[str]
    rfc3161_token_b64: str | None = Field(default=None)

    def to_manifest_block(self) -> dict:
        block: dict = {
            "rekor_api_version": self.rekor_api_version,
            "log_id": self.log_id,
            "log_index": self.log_index,
            "body_b64": self.body_b64,
            "checkpoint_envelope": self.checkpoint_envelope,
            "inclusion_proof_hashes": list(self.inclusion_proof_hashes),
        }
        if self.rfc3161_token_b64 is not None:
            block["rfc3161_token_b64"] = self.rfc3161_token_b64
        return block

    @classmethod
    def from_manifest_block(cls, block: Mapping[str, object]) -> "RekorAnchorV2":
        if block.get("rekor_api_version") != 2:
            raise RekorV2AnchorMalformed(
                "block rekor_api_version is not 2 (not a v2 anchor block)"
            )
        try:
            hashes_field = block["inclusion_proof_hashes"]
            if not isinstance(hashes_field, list):
                raise TypeError("inclusion_proof_hashes is not a list")
            return cls(
                rekor_api_version=2,
                log_id=str(block["log_id"]),
                log_index=int(block["log_index"]),  # type: ignore[arg-type]
                body_b64=str(block["body_b64"]),
                checkpoint_envelope=str(block["checkpoint_envelope"]),
                inclusion_proof_hashes=[str(h) for h in hashes_field],
                rfc3161_token_b64=(
                    str(block["rfc3161_token_b64"])
                    if block.get("rfc3161_token_b64") is not None
                    else None
                ),
            )
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise RekorV2AnchorMalformed(
                f"invalid v2 anchor block: {exc}"
            ) from exc


@dataclass(frozen=True, slots=True)
class RekorV2VerifyDetail:
    """Discriminated per-step result of verifying a Rekor v2 anchor."""

    leaf_digest_ok: bool
    leaf_sig_ok: bool
    checkpoint_sig_ok: bool
    inclusion_proof_ok: bool
    api_version: str | None
    log_index: int | None
    checkpoint_origin: str | None
    tree_size: int | None
    timestamp_ok: bool = False
    trusted_time: datetime | None = None
    errors: tuple[str, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return (
            self.leaf_digest_ok
            and self.leaf_sig_ok
            and self.checkpoint_sig_ok
            and self.inclusion_proof_ok
        )


def load_trusted_log_keys(
    allowlist: Mapping[str, str] | None = None,
) -> dict[str, Ed25519PublicKey]:
    """Decode an origin -> base64 raw Ed25519 pubkey allowlist into keys.

    Defaults to KNOWN_REKOR_V2_LOG_KEYS, which is empty until the production
    Rekor v2 log key is pinned. An empty allowlist makes every v2 checkpoint
    signature verification fail closed (no trusted origin matches).
    """
    source = KNOWN_REKOR_V2_LOG_KEYS if allowlist is None else allowlist
    keys: dict[str, Ed25519PublicKey] = {}
    for origin, b64 in source.items():
        raw = base64.b64decode(b64, validate=True)
        keys[origin] = Ed25519PublicKey.from_public_bytes(raw)
    return keys


def verify_rekor_v2_anchor(
    *,
    manifest_body_bytes: bytes,
    block: Mapping[str, object],
    trusted_log_keys: Mapping[str, Ed25519PublicKey],
    trusted_tsa_roots: list[str] | None = None,
) -> RekorV2VerifyDetail:
    """Verify a Rekor v2 anchor block against the signed manifest body bytes.

    Raises RekorV2AnchorMalformed only if the block is not a structurally
    valid v2 anchor (a precondition / dispatch failure), and StrictJsonError
    (conformance_verifier) when the strict JSON region refuses the leaf
    (AN-GATE-1 D4). All cryptographic
    outcomes are reported as per-step booleans in the returned detail.
    """
    anchor = RekorAnchorV2.from_manifest_block(block)

    errors: list[str] = []

    leaf = None
    try:
        leaf_raw = base64.b64decode(anchor.body_b64, validate=True)
        leaf = parse_rekor_leaf(loads(leaf_raw, "transparency_log leaf [js:rv2.1]"))  # __an_js_strict_v1__
        if leaf.api_version != "0.0.2":
            errors.append(
                f"leaf is hashedrekord {leaf.api_version}, expected 0.0.2"
            )
            leaf = None
    except (binascii.Error, ValueError, RekorEntryError) as exc:
        errors.append(f"leaf parse failed: {exc}")

    leaf_digest_ok = False
    if leaf is not None:
        expected_digest = hashlib.sha256(manifest_body_bytes).hexdigest()
        if leaf.digest_hex == expected_digest:
            leaf_digest_ok = True
        else:
            errors.append(
                "leaf digest does not match sha256(manifest body bytes)"
            )

    leaf_sig_ok = False
    if leaf is not None:
        try:
            leaf_pub = load_der_public_key(leaf.leaf_public_key_der)
            if not isinstance(leaf_pub, ec.EllipticCurvePublicKey):
                errors.append("leaf public key is not an EC key")
            elif not isinstance(leaf_pub.curve, ec.SECP256R1):
                errors.append(
                    f"leaf public key curve is not P-256: {leaf_pub.curve.name}"
                )
            else:
                leaf_pub.verify(
                    leaf.leaf_signature_der,
                    manifest_body_bytes,
                    ec.ECDSA(hashes.SHA256()),
                )
                leaf_sig_ok = True
        except InvalidSignature:
            errors.append(
                "leaf ECDSA signature does not verify over manifest body bytes"
            )
        except (ValueError, TypeError) as exc:
            errors.append(f"leaf signature verification error: {exc}")

    # __nous_s92_v2_timestamp_wiring_v1__
    timestamp_ok = False
    trusted_time: datetime | None = None
    token_b64 = anchor.rfc3161_token_b64
    if token_b64 is not None and leaf is not None:
        try:
            token_der = base64.b64decode(token_b64, validate=True)
            ts_detail = verify_rfc3161_timestamp(
                token_der=token_der,
                timestamped_data=leaf.leaf_signature_der,
                trusted_roots=trusted_tsa_roots,
            )
            timestamp_ok = ts_detail.ok
            if ts_detail.ok:
                trusted_time = ts_detail.gen_time
            else:
                errors.extend(f"timestamp: {e}" for e in ts_detail.errors)
        except (binascii.Error, Rfc3161Malformed) as exc:
            errors.append(f"timestamp parse failed: {exc}")

    checkpoint = None
    try:
        checkpoint = parse_checkpoint(anchor.checkpoint_envelope)
    except CheckpointError as exc:
        errors.append(f"checkpoint parse failed: {exc}")

    checkpoint_sig_ok = False
    if checkpoint is not None:
        trusted = trusted_log_keys.get(checkpoint.origin)
        if trusted is None:
            errors.append(
                f"checkpoint origin {checkpoint.origin!r} is not in the "
                f"trusted log key allowlist"
            )
        else:
            try:
                verify_checkpoint_ed25519(
                    checkpoint,
                    key_name=checkpoint.origin,
                    public_key=trusted,
                )
                checkpoint_sig_ok = True
            except CheckpointError as exc:
                errors.append(f"checkpoint signature: {exc}")

    inclusion_proof_ok = False
    if checkpoint is not None:
        try:
            leaf_bytes = base64.b64decode(anchor.body_b64, validate=True)
            proof = [
                base64.b64decode(h, validate=True)
                for h in anchor.inclusion_proof_hashes
            ]
            verify_inclusion_proof(
                leaf_hash=rfc6962_leaf_hash(leaf_bytes),
                log_index=anchor.log_index,
                tree_size=checkpoint.tree_size,
                proof=proof,
                root_hash=checkpoint.root_hash,
            )
            inclusion_proof_ok = True
        except (binascii.Error, ValueError, InclusionProofError) as exc:
            errors.append(f"inclusion proof: {exc}")

    return RekorV2VerifyDetail(
        leaf_digest_ok=leaf_digest_ok,
        leaf_sig_ok=leaf_sig_ok,
        checkpoint_sig_ok=checkpoint_sig_ok,
        inclusion_proof_ok=inclusion_proof_ok,
        api_version=(leaf.api_version if leaf is not None else None),
        log_index=anchor.log_index,
        checkpoint_origin=(
            checkpoint.origin if checkpoint is not None else None
        ),
        tree_size=(checkpoint.tree_size if checkpoint is not None else None),
        timestamp_ok=timestamp_ok,
        trusted_time=trusted_time,
        errors=tuple(errors),
    )


def _verify_pce_receipt(pce_bytes: bytes, receipt_bytes: bytes) -> None:
    receipt = loads(receipt_bytes, "pce.anchor.json [js:rv2.2]")
    if not isinstance(receipt, dict):
        raise ValueError("expected receipt object")
    version = receipt.get("pce_anchor_schema_version")
    if type(version) is not int or version != 1:
        raise ValueError("unsupported receipt version")
    if receipt.get("anchored_pce_sha256") != hashlib.sha256(pce_bytes).hexdigest():
        raise ValueError("envelope digest mismatch")
    block = receipt.get("rekor_v2")
    if not isinstance(block, dict):
        raise ValueError("missing inclusion record")
    detail = verify_rekor_v2_anchor(
        manifest_body_bytes=pce_bytes, block=block, trusted_log_keys=load_trusted_log_keys(),
    )
    if not detail.ok or (block.get("rfc3161_token_b64") is not None and not detail.timestamp_ok):
        raise ValueError("invalid inclusion record")
    token = base64.b64decode(receipt["pce_rfc3161_token_b64"], validate=True)
    if not verify_rfc3161_timestamp(token_der=token, timestamped_data=pce_bytes).ok:
        raise ValueError("invalid envelope timestamp")
