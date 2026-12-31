<!-- __session98_runtime_conformance_doc_v1__ -->
# Runtime Conformance

**Status:** shipped v5.13.0 (26 May 2026); `nous conformance certify` CLI
verdict-print fixed in v5.13.1. First anchored certificate verified
end-to-end against the live Sigstore Rekor v2 log at log_index 4653352.

---

## What this is

The SMT cost proof (see `docs/SMT_VERIFICATION_DESIGN.md`) proves that the
program's declared cost envelope stays inside its cost cap on every path the
declarations allow. It is a statement about the declarations: a run can
exceed what it declared, and the proof says nothing about any particular run
that actually happened.

The runtime conformance certificate closes that gap. Given a signed execution
trace, `nous conformance certify` re-derives the proof bounds from the signed
source and pricing, recomputes the realized cost from the trace under those
exact rates, and emits a standalone Ed25519-signed `conformance.json` recording
whether that specific run stayed inside the envelope the static proof assumed.

The static proof is about all runs. The certificate is about one run. Together
they bridge probabilistic execution and deterministic evidence: the runtime is
probabilistic, the evidence is signed, byte-deterministic, and offline-checkable.

---

## The obligations

<!-- __s512_dc6_conf_v1__ -->
`verify_conformance` computes eight independent booleans (a certificate of
schema 1 carries six; `sequence_ok` came with schema 2 and
`codegen_binding_ok` with schema 4); the overall verdict (`conformant`) is
their conjunction, so an auditor sees exactly which one broke.

1. **binding** -- the re-derived spec and supplied pricing match the manifest's
   signed source/spec/pricing hashes, and the trace claims those same hashes.
2. **surface** -- every soul and gated action in the trace was declared by the
   proof (an undeclared soul raises a precondition error, not a soft pass).
3. **assumption_discharge** -- per-event token counts are within each soul's
   declared bounds; per-soul call count is within max_ticks; the max observed
   tick is below max_ticks. Under certificate schema 5 a recorded output count is
   within its bound when it is at most max_output_tokens x the soul's
   reasoning multiplier; schema 4 or lower compares it with max_output_tokens.
4. **bound_transfer** -- the realized total, recomputed in Decimal under the
   proof's own rates, is at or below the cost cap. Under schema 5 an event
   costs input rate x input tokens + output rate x output tokens: recorded
   output tokens are billed tokens, reasoning included, and the multiplier
   does not apply to them. Schema 4 or lower charged the multiplier on
   recorded output tokens, and its certificates are recomputed under that
   rule.
5. **authorization** -- every gated-action event carries a valid approver
   attestation bound to that exact event (vacuously true when no gated actions
   are declared; the gated set is declared in signed source via
   `law gated(<action>)` and re-derived by the verifier -- S141).
6. **trace_signature** -- the trace's own Ed25519 signature verifies.
7. **sequence** -- every sequence law of the re-derived spec holds over the
   trace's action-labelled events (vacuous when the spec declares none).
8. **codegen_binding** -- the `codegen_sha256` values present among the
   trace, the manifest and the re-derived program agree (vacuous when fewer
   than two are present). It evidences that the trace names the compiled
   program; it does not show that the run executed it.

Structural impossibilities -- a soul the proof never declared, an unknown event
kind, a priced tool_call the cost MVP cannot model -- raise a typed precondition
error rather than returning a verdict. This is the refuse-over-guess axiom: the
verifier reports a boolean for every evaluable obligation and refuses only when
no verdict is possible.

The bounds are always re-derived from the signed `smt_spec_sha256`, never read
from any unsigned block. An advisory `proof_assumptions` sibling may accompany a
manifest, but it is tamperable and is never trusted for verification.

---

## Using it

```
nous conformance certify <trace.json> \
  --manifest <manifest.json> \
  --prices <pricing.toml> \
  --source <source.nous> \
  --out <conformance.json> \
  [--key-path <signing.key>] \
  [--issued-utc <ISO8601>] \
  [--anchor rekor_v2]
```

The command re-derives the spec from the signed source and pricing, runs the
checks, builds the certificate, signs it with a persistent Ed25519 key
(default `~/.local/share/nous/keys/signing.key`), and writes
`conformance.json`. A non-conformant run is still a legitimate signed result:
the certificate records `conformant: false` with the failing obligations in its
`errors` field, and the command exits 0 (a produced, signed verdict). Exit 2 is
reserved for precondition errors (structurally unusable inputs).

`nous conformance verify` re-derives the bounds from the source and prints
six of the booleans (all but sequence and codegen_binding; a failure of
either is printed among the failures, and a certificate carries both)
without emitting a certificate. It checks the manifest's
Ed25519 signature under the key the manifest carries and refuses one that
does not verify (INTEGRITY, exit 1). With `--expect-signer`, and
`--expect-manifest-signer` when the manifest's key differs, the trace and
the manifest must be signed under those keys, as in the offline verifier;
a PASS then evidences signing by the holder of each key. Without them it
prints `signers NOT PINNED`: each signature was checked only under the key
its file carries, and a PASS says nothing about who signed.
<!-- __xf5_xd2_pins_v1__ -->
When the manifest's solver verdict is not `proven`, verify and certify
print one more line, `solver verdict`, naming it: the run may conform,
but the cost bound it is checked against is not established. The exit
code and the certificate are unchanged. <!-- __xd5_outside_docs_v1__ -->

---

## Why a standalone certificate

The certificate is deliberately a separate artifact, not a block fused into the
dossier manifest. It references the manifest by the manifest's three signed
hashes (source, spec, pricing) and the trace by the SHA-256 of the trace's
canonical body. This mirrors the SCITT architecture's separation of a Signed
Statement from the artifacts it describes, and it preserves a one-to-many
relationship: one static proof can have many conformance certificates, one per
run. It also keeps the manifest byte-identical, so its already-shipped offline
verifier and any stored manifests are unaffected.

---

## Anchoring

With `--anchor rekor_v2` the certificate's own canonical body bytes are
submitted to the tile-backed Sigstore Rekor v2 log, and the returned inclusion
proof is stapled into the certificate as a `transparency_log` sibling. The
sibling lives outside the signed body (the SCITT protected/unprotected split),
so the certificate's signature stays valid whether or not the certificate is later
anchored, and the anchor is never computed over bytes that contain itself. The
anchor reuses the same artifact-agnostic Rekor v2 write path and read-path
verifier the dossier uses; no new cryptography is introduced.

---

<!-- __session103_trace_emission_doc_v1__ -->
## Emitting a trace from a run
Since v5.18.0 the interpreter runtime can emit the signed trace it was
previously only able to verify. `nous run <file>.nous --emit-trace` runs
the program and writes `trace_<world>_<mode>.json`: a `TraceEnvelope`
signed with an ephemeral, per-run Ed25519 key.

- **Refused after a policy's stop.** The trace has no event for a policy
  decision. When a policy ended a cycle of the run, no trace is written and
  the command exits 1; the unsigned run log holds the stop (19.0.0).
- **Opt-in.** Without `--emit-trace`, `nous run` behaves exactly as before
  and writes no trace. The flag adds the evidence; it changes nothing else.
- **Subject binding computed up front.** Before the first cycle runs, the
  three subject digests (`source_sha256`, `smt_spec_sha256`,
  `pricing_sha256`) are derived by `run_shas.compute_run_shas`, using the
  same parse, pricing load, and `emit_smt` call as the dossier path, so a
  run's trace binds to the identical artifacts as its compliance dossier.
  If the program cannot be priced or parsed, the run is refused fail-fast,
  before any execution -- refuse over guess.
- **What is recorded.** One `llm_call` event per soul cognition step and
  one `message` event per `speak`. In `dry-run` mode the `llm_call` events
  carry zero tokens; in `live` mode they carry the real input/output token
  counts. Since v5.19.0 the `action` field carries the sequence label for a
  speak whose message type is declared in `world.events` (implicit-by-name
  binding); think/llm_call events and undeclared messages stay null. Labels
  <!-- __s104_doc_action_bind_v1__ -->
  are bound at the speak site. Since v5.20.0 a conformance verdict also
  reports `sequence_vacuous`: laws that passed only because their event
  never occurred in the trace are listed explicitly rather than counted
  as passing, so an auditor can tell a satisfied law from an empty one.
  <!-- __s104_doc_vacuous_v1__ -->
- **Verifiable offline.** The written envelope verifies with
  `nous_trace.verify_trace_signature` (or any holder of the embedded public
  key) using `cryptography` alone -- tamper-evident, no NOUS install needed.
  Trust-root anchoring of the trace (Rekor) follows the dossier path and is
  subsequent work.
- **Scope.** v5.18.0 instruments the interpreter path (`nous run`,
  `nous_ast_runner`). Emission from the compiled (codegen) runtime and the
  `POST /v1/run` execute mode are subsequent stages.

## Offline verification

A standalone `verify_conformance_offline.py` ships alongside the certificate. It
runs with `cryptography` plus the standard library only -- no NOUS install. It
checks the certificate's Ed25519 signature, the certificate-to-trace and
certificate-to-manifest bindings, the trace's own Ed25519 signature, the
internal consistency of the recorded verdict, and -- when the certificate is
anchored -- the full Rekor v2 inclusion proof over the certificate body.

<!-- __nt_v2_recompute_wire_v1__ -->
When the certificate carries the spec canon (`obligations_canon`, whose
sha256 equals the manifest's `smt_spec_sha256`), the offline verifier also
recomputes the cost obligations from `trace.json`: binding by sha-equality
through the canon, the tool and soul surface, assumption discharge
(per-event tokens, per-soul call count, max tick) and bound transfer
(`realized_total`, exactly). It reads `trace.json` strictly (ASCII, no
duplicate key, no float) and fails when a recomputed value disagrees with
the recorded one. `authorization_ok` and `sequence_ok` remain the recorded
booleans. A certificate without the canon prints NOT RECOMPUTED.

<!-- __x_g4_wording_v1__ -->
**Scope, stated honestly.** The offline verifier checks, by Ed25519 signature
and sha256 binding, that the signed verdict verifies under the key the
certificate carries and is bound to these exact artifacts. That key names no
signer on its own, so the verifier gives no PASS without a key the auditor
supplies (NT-GATE-1 V3):

    python3 -I verify_conformance_offline.py --expect-signer BASE64 \
        [--expect-manifest-signer BASE64]

`--expect-signer` is the certificate signer's raw Ed25519 public key in
base64, obtained out of band. `manifest.json` must be signed by the
`--expect-manifest-signer` key when it is given, else by the same key; its
signature is checked over its body without `signature` and
`transparency_log`. A run without `--expect-signer` exits 2; a certificate
or manifest signed by any other key exits 1. Who holds each key is still
established out of band. `-I` keeps Python from importing modules from the bundle's
directory, which its sender controls: without it, a module planted
there runs in place of the standard library's.

<!-- __nt_v3_classes_docs_v1__ -->
Exit codes: 0 PASS, 1 INTEGRITY (a signature, a binding or a recomputation
fails), 2 ENVIRONMENT (no key, a malformed or unexpected argument, a missing
dependency), 3 OUTSIDE (signed by the expected key or keys, and the
certificate records a non-conformant run, or the manifest's solver verdict
is not `proven`, so its cost bound is not established; integrity checks
come first). The last line of stdout names
the class (`CLASS: PASS`), and the output ends with a NOT CLAIMED list:
what a PASS does not establish. The public `/v1/verify-conformance` and
`/v1/verify-dossier` endpoints take the same optional `expected_signer_b64`
request field; absent, their responses are unchanged. It does **not**
re-derive the SMT bounds offline; that requires the toolchain and is the
online `nous conformance verify` path. RFC 9943 (SCITT) asks a relying party
to trust the issuer's verification key and identity; `--expect-signer` is
where the relying party supplies that key, and the verifier gives no PASS
without it.

<!-- __apig_outside_docs_v1__ -->
The public `/v1/verify-conformance` endpoint, and
`conformance.verify_certificate_from_json` behind it, answer
`verify-conformance/v2`. When a manifest is given they check the
manifest's Ed25519 signature over its body without `signature` and
`transparency_log` (`manifest_signature`), under the optional
`expected_manifest_signer_b64` request field when it is given, else
under the key the manifest carries; unlike the CLI and the offline
verifier they do not fall back to the certificate signer's key. The
verdict is OUTSIDE when every check that ran passed, the trace and the
manifest were both given, the certificate records a conformant run,
and the manifest's solver verdict is not `proven`; `solver_verdict`
names that verdict. A certificate that records a non-conformant run
stays FAIL there (the CLI's exit 3 covers both). Who holds either key
is still established out of band.

<!-- __apis1_strict_docs_v1__ -->
Before any other check, the endpoint reads `certificate_json`,
`trace_json` and `manifest_json` through the offline verifier's strict
JSON parse; an input it refuses (a duplicate member name, a non-finite
number token, bytes that are not UTF-8, a byte order mark) is
MALFORMED with that parse's message (APIS-1). The library function
behind it still parses leniently.

---

## What a cost-bearing certificate discloses

<!-- __nt_v1d_disclosure_doc_v1__ -->
When the manifest declares a cost proof (`cost_farkas_sha256`),
`nous conformance certify` embeds the governing spec canon as
`obligations_canon`, and the canon is part of the signed certificate. An
offline verifier needs it to re-derive the cost system before it grades
`cost.farkas.json`, and `nous vsa emit` refuses a cost leg whose
certificate does not carry it.

The canon carries, per soul, the model rates and the token estimates (input
and output tokens, reasoning multiplier), the currency, the NOUS version
(`NV`), and the governance lines: gated actions (`GA`), quorums (`GQ`),
sequence laws (`SA`/`SD`) and declared events (`DE`). Without it, a
certificate bundle showed each soul's per-call cost as one rational (in
`cost.farkas.json`), the cap and `max_ticks`, but not the rate and token
decomposition and not the governance lines.

Decision (operator, 2026-10-27): accepted for v1. A dossier already ships
the whole `source.nous`, which holds every one of these lines, so the canon
adds no disclosure beyond the primary artifact. It makes the same content
available in the certificate bundle, where the auditor needs it to check
the cost proof; withholding it would give the auditor less than the check
requires.

When the alternative would apply: a deployment that must hand over a
certificate without its policy. That needs a new signed commitment over the
cost lines alone (a new manifest field), its own signing ceremony,
irreversible for manifests already issued, and changes to `vsa emit` and to
the offline verifiers. It is not built and needs its own Innovation Gate.

---

## Honest limitations

- The certificate checks that the **trace** conforms, not that the trace faithfully
  records reality. Interpreter-path trace emission shipped in v5.18.0
  (`nous run --emit-trace`); action-label binding for speaks shipped in
  v5.19.0 (interpreter path); compiled-path emission shipped in v5.22.0
  (S118/v5.28.0: the compiled path now records the real producing soul
  and emits one zero-token `llm_call` event per cognition step, so a
  compiled-path certificate evaluates the surface and assumption-
  discharge obligations over the declared souls at dry-run parity with
  the interpreter; live-token attribution on the compiled path remains
  deferred, as threading real token counts out of the generated module
  would require a codegen change that breaks the template byte-identity
  gate; events earlier than v5.28.0 carried the reserved `unknown_soul`
  sentinel and no `llm_call` events).
  <!-- __s105_doc_compiled_path_v1__ --> <!-- __s118_doc_compiled_attribution_v1__ --> Since
  v5.20.0 the static verifier warns (SEQ-PROD) when a sequence law
  references an event no soul emits via speak -- the law can never fire.
  <!-- __s104_doc_limitation_v1__ --> <!-- __s104_doc_seqprod_v1__ -->
  Full faithfulness against a malicious runtime still needs a TEE or
  hardware attestation.
- The cost MVP models llm_call token cost only. Priced tool calls and
  sequence/ordering obligations (authenticate-before-access, no-send-after-read,
  per-tick call limits) are future work and are where Z3 becomes load-bearing
  for the runtime path; the cost MVP itself needs only interval checks and a
  Decimal sum. (S512: obligation 7 checks the declared sequence laws, and
  assumption_discharge checks per-soul call counts against max_ticks; priced
  tool calls remain future work.)

## Authorization obligation (#5): scope and limits
<!-- __s139_u3_authorization_scope_doc__ -->

Until S139 the authorization obligation was vacuously true, and the
reason was not a design choice: the verifier signed
`trace.canonical_body_bytes() + seq` as the attestation preimage, but
the canonical trace body INCLUDES each event's attestation, including
its own `signature_b64`. That is a self-referential preimage with no
fixed point over Ed25519, so no verifying attestation could ever be
constructed -- the obligation was unsatisfiable, not merely unwired.

S139 replaced the preimage with a domain-separated, envelope-bound,
identity-bound construction that excludes the attestation's own
signature:

```
nous-gated-action-approval:v1|<smt_spec_sha256>|<seq>|<action>|<principal_id>
```

and added the issuer-side signer `sign_gated_action(...)`. The
construction is orthogonal to `canonical_body_bytes`, so every existing
trace signature and conformance certificate stays byte-identical.

**What obligation #5 now verifies**, offline, with `cryptography` +
stdlib alone, for each event the trace labels `gated_action`:

- an approval attestation is present (absence fails the obligation);
- it is bound to that exact event by `approved_seq == seq`;
- its Ed25519 signature verifies over the approval preimage, which
  binds the exact decision (`seq`, `action`), the approver
  (`principal_id`), and the exact proof envelope (`smt_spec_sha256`).
  An attestation therefore cannot be replayed onto a different action
  or a different world: changing the action or the envelope sha breaks
  signature verification.

This is the technical form of the EU AI Act Article 14 requirement for
a tamper-evident, identity-bound record at decision time: the approval
is evidence a third party can re-check, not a record the system wrote
about itself.

**What obligation #5 does NOT prove** (honest boundary):

- *Completeness of the labelling (CLOSED in v5.41.0).* The set of
  actions that REQUIRE an approval (`gated_actions`) is declared in
  the signed source via `law gated(<action>)`, folded into the SMT
  spec, and covered by `smt_spec_sha256`. The verifier re-derives it
  from the sha-bound source and never consults the advisory
  `proof_assumptions` sibling. A tampered sibling can neither remove
  gating (a no-attestation event still fails) nor add it (an
  undeclared gated event still refuses). See `docs/GATED_ACTIONS.md`.
  Runtime emission (v5.42.0) closes the careless case: the recorder
  derives the gated set from the same signed source the verifier
  re-derives and labels every occurrence `gated_action` with no
  manual step. The remaining honest boundary is the malicious case
  -- a hand-built trace that mislabels a gated action as `message`
  evades obligation #5 until the trace is bound to signed
  instrumentation (a codegen digest); that is a separate arc.
  <!-- __s142_u4_runtime_conformance_doc_v1__ -->
- *Key trust.* The verifier checks, by Ed25519 signature, that SOME key
  bound to the
  `principal_id` label signed the decision, not that it is the key the
  policy authorises. Approver-key trust is a separate layer, exactly as
  manifest-author-key trust is separate from manifest signature
  verification.
