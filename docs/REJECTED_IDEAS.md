# NOUS Rejected Ideas Ledger

<!-- __s198_rejected_ideas_ledger_v1__ -->

The Innovation Gate's negative output, made durable. When the Gate says DO NOT
BUILD, the reasoning is recorded here so it is not rediscovered from scratch and so
a future session does not re-propose a consciously-declined idea. Read before
proposing a new arc.

Discipline: append-only. A superseded rejection is annotated, never deleted; if a
revisit trigger fires and the idea is reconsidered, add a note pointing to the new
decision rather than removing the entry. Never seed a strawman: every entry is a
real idea that was actually considered and actually rejected, with its real recon
trail.

## CRITICAL distinction (do not mix two registers)

This ledger is for DO-NOT-BUILD ideas only.

BUILD-ELIGIBLE-DEFERRED frontiers -- closure attestation, the counterfactual-
invariance certificate, the Santander mech-gov interop, value-chain obligation
provenance -- are the OPPOSITE: the Gate said build-eligible, just not yet. They
live in their own design docs plus each session handoff's banked-frontier section,
NOT here. Do not file a deferred frontier as a rejection; do not treat a rejection
as merely deferred.

## Entry format

One block per rejected idea:

- Idea: one line, what was proposed.
- Searches run: the reproducible reconnaissance (so the rejection can be re-checked
  against a changed landscape).
- Rejection reason: one or more of -- commoditized / weak-or-absent security
  property / violates the honest boundary / composable-from-existing-primitives
  (name them) / duplicates shipped work / poor strategic leverage.
- Revisit trigger: the specific condition under which to reconsider. State "not
  yet" (a condition that could change) distinctly from "never" (a structural
  rejection that no landscape change reopens).

## Rejections

### R1 -- tlog-proof@v1 relabel of the envelope set-bundle (S196)

- Idea: reuse the Sigstore tlog-proof@v1 inclusion-proof format to label the
  envelope witness fan (the k-of-n cosignature set-commitment bundle).
- Searches run: C2SP tlog-cosignature spec review; Sigstore tlog-proof@v1 schema
  read; envelope_witness.py fan/leaf-order derivation trace.
- Rejection reason: weak-or-absent security property / violates the honest boundary.
  tlog-proof@v1 is a SINGLE-ENTRY inclusion format -- it attests one leaf's presence
  in a log. The witness fan is a SET commitment over n cosignatures (fan order ==
  leaf order == checkpoint order). Relabeling a set-bundle as a single-entry
  inclusion proof would misdescribe what the artifact evidences, an honest-boundary
  erosion. The 0x04 cosignature quorum path already carries the set correctly; no
  relabel is needed.
- Revisit trigger: not yet -- if a genuine single-entry inclusion use case ever
  appears (one leaf, one log, one inclusion claim), tlog-proof@v1 is the right
  format for THAT case, but never for the set-bundle fan.

### R2 -- NL->NOUS drafting via external-API LLM (prompt-grounding + bounded parse-retry) + intent-diff v2 (S219)
- Idea: let a user describe intent in English and receive NOUS source they review,
  drafted by an external-API LLM (DeepSeek v4-flash) grounded on the live EBNF + held-out
  few-shot, gated by a bounded parse-retry loop; plus the intent-diff v2 variant (the LLM
  proposes a verified-property checklist, the user confirms, a deterministic diff compares
  it against verifier output).
- Searches run: in-session R3 measurement, not a web recon. draft_spike.py over DeepSeek
  v4-flash (temperature 0, thinking disabled), grounded on distilled live v2.0 EBNF + three
  held-out few-shot bodies (router, scheduler, aml -- zero fixture bodies in the prompt),
  N=10 locked fixtures (9 = shipped templates, held out of the prompt) + a 4-fixture novel
  probe. Bounded retry appended the exact parser error. Four marks per fixture: first-pass
  parse / post-retry parse / verify-ok / intent-match.
- Result: first-pass parse 10/10 locked after a routing-grounding fix, but verify-ok 4/10
  and intent-match <= 2/10 (fixtures 01 and 07 are R2-class: they parse, verify clean, and
  encode the WRONG guarantee -- a per-cycle cap read as a total cap; a Publisher that
  re-listens the Draft so publish is not strictly gated behind the passing Review). Novel
  clean floor: 1/4 verify-ok. Parse rate and verify-ok moved in opposite directions across
  two prompt-grounding versions, so the parse numbers are prompt-fitting, not a stable
  estimate of drafting quality.
- Rejection reason: violates the honest boundary (drafts that parse and verify-clean but
  encode the wrong guarantee are silent R2 overclaims the parse ceiling hides) / weak
  strategic leverage (the wall is SEMANTIC, not syntactic; parse-level fixes do not clear
  it). intent-diff v2 falls with the arc: it SURFACES divergence but does not make the
  draft correct -- the user hand-corrects a wrong draft every time, and the checklist is
  itself LLM-extracted.
- Revisit trigger: not yet -- reopens only on a mechanism that closes the SEMANTIC gap:
  (a) a verify-ERROR-feedback repair loop (feed verify_program ERROR items back into the
  model, NOT just parser errors -- the one lever this spike did not test), or (b) a
  NOUS-semantics-tuned self-hosted model. NOT "better prompt". NOT GCD (guaranteed-valid
  decoding) alone -- GCD closes the syntactic gap, and R3 failed on the semantic axis.

### R3 -- durable-mark durability benchmark / removal-attack harness (S246)

- Idea: build a NOUS-side image-watermark durability harness -- embed marks, run
  removal/transformation attacks (re-encode, crop, compression, adversarial),
  score survival -- as the durability leg of a two-axis provenance-mark teardown.
- Searches run: WAVES repo + project page + arXiv 2401.08573 (ICML 2024) verified
  current -- 26+ attacks, Performance-vs-Quality 2D plots, HF datasets,
  leaderboard, still the reference; a May 2026 removal paper (arXiv 2605.16796)
  cites it as the benchmark. IMATAG API docs (issuer-gated detection, stored key,
  403 without contract). Image-domain impossibility/coupling anchors:
  arXiv 2311.04378 (strong watermarking impossible incl. private-detection
  setting), 2502.04901 (difficulty of robust + publicly-detectable), 2509.10577
  (sharp coding-limit threshold). NOTE: arXiv 2603.14968, cited in the kickoff as
  the secret-key impossibility anchor, is a TEXT/LLM framework paper (TTP-Detect),
  not an image-domain impossibility theorem; its coupling claim is real but the
  domain and genre are wrong for this lane.
- Rejection reason: duplicates shipped work (WAVES owns the durability leg,
  open-source, standardized, maintained) / poor strategic leverage (a rebuilt
  harness contributes nothing WAVES has not published and inherits its maintenance
  burden) / patent-dense field (IMATAG and others assert watermarking patents;
  building embed/detect wades in, a citation map does not). The durability axis is
  empirically measurable but is not a NOUS moat and sits outside the
  manifest-evidence substrate.
- Revisit trigger: never rebuild. If a durability measurement is ever required,
  use or extend WAVES; do not re-implement. SCOPE NOTE: this rejection covers the
  HARNESS only. The narrow a50-style two-axis MAP (durability CITED from WAVES,
  independent-verifiability CLASSIFIED as a structural trust-model property, no
  measurement claim, no "proves") is BUILD-ELIGIBLE-DEFERRED, not rejected -- it
  lives in its design doc + the S246 handoff banked-frontier section, banked
  behind the OJ flip and the 2 Dec 2026 Article 50(2) marking date.

### R4 -- fork or wrap an existing EU AI Act compliance tool as a NOUS surface (S262)

- Idea: adopt one of the many open-source EU AI Act tools (Annex IV documentation
  generators, codebase compliance scanners, AI-governance platforms) as a NOUS
  front-end or evidence producer, by forking it or wrapping it as a dependency,
  instead of leaving that layer alone.
- Searches run: two curated indexes read live 2026-07-25 --
  github.com/morganrcu/awesome-eu-ai-act and github.com/GenAI-Gurus/awesome-eu-ai-act;
  individual tools inspected from their own READMEs -- Venturalitica SDK, VerifyWise,
  EuConform, systima-ai/aiact-docs, ai-act-conformity-pack, ark-forge/mcp-eu-ai-act;
  adjacent-substrate repos inspected in the same pass -- sigstore/model-transparency
  (PyPI model-signing; README + pyproject + issue #111), the c2pa-org inventory
  (public-testfiles CC-BY-SA-4.0, softbinding-algorithm-list CC-BY-4.0 updated
  2026-02-18, specifications, conformance-public), RFC 9943 (SCITT architecture,
  published), draft-ietf-scitt-scrapi, and draft-fassbender-scitt-time-anchor-01
  (external temporal anchoring, April 2026).
- Rejection reason: commoditized / violates the honest boundary / poor strategic
  leverage.
  COMMODITIZED: the Annex IV document-generation layer has dozens of entrants and
  two curated indexes maintained for it. It is a filled space, and NOUS is not in
  it.
  HONEST BOUNDARY: at least one of these tools markets a certification tier using
  the reserved vocabulary this project restricts to the Z3/Farkas legs, and hands
  back an opaque identifier resolvable only at the vendor's own verification
  endpoint. That endpoint is a NEW TRUST ROOT -- the same registry-as-trust-root
  failure mode confirmed on the OPSF spec-track. A fork imports BOTH the vocabulary
  and the trust root into a codebase whose entire differentiator is declining them.
  LEVERAGE: NOUS emits offline-checkable evidence about execution, not documents
  assembled from questionnaires. The fork would add maintenance in the commodity
  layer and none in the substrate.
- Revisit trigger: NEVER for the fork or the wrap. No landscape change reopens it;
  the objection is structural (vocabulary plus trust root), not competitive.
  SCOPE NOTE -- this rejection covers ADOPTION ONLY. Three things it does NOT cover:
  (a) READING these tools as prior art, which the Innovation Gate's Prior Art
  section requires and which this recon performed;
  (b) sigstore/model-transparency, which is NOT rejected and instead carries a
  standing PRIOR-ART OBLIGATION. It is the closest architectural neighbour to the
  NOUS signing substrate -- DSSE envelope wrapping an in-toto statement, wrapped in
  a Sigstore bundle, anchored in Rekor -- over model files rather than over
  published artifacts and execution evidence. Any future Gate touching signing,
  anchoring, DSSE or in-toto must name it in Prior Art and answer Commodity vs Moat
  against it by name;
  (c) c2pa-org/public-testfiles, which is an OPEN and UN-GATED question, filed here
  only so it is not mistaken for part of this rejection. Vendoring third-party
  conforming test files would let the a50 degradation measurement run on inputs
  whose provenance NOUS did not control. It needs its own Gate. First kill
  criterion: the licence is CC-BY-SA-4.0 (share-alike), not CC-BY.

### R5 -- a second cost-cap certificate at cap = declared total, to print a tight bound (S400)

- Idea: beside the cost-cap Farkas certificate, extract a second one with
  the cap set to the declared total (its contradiction is "0 < 0"), so
  that `nous verify --smt` could print the declared total as the proven
  bound instead of the cap.
- Searches run: source trace of smt_emit.emit_smt,
  cost_farkas.build_cost_system and smt_verify.format_verdict at
  e8019b2; container probe on aml_transaction_governance.nous:
  extract_cost_certificate at cap 3/2000 reads "0 < 0" and grades true,
  at 3/2000 - 10^-9 it returns None (docs/COST_BOUND_DISPLAY_DESIGN.md
  section 3).
- Rejection reason: duplicates shipped work / violates the honest
  boundary. The emitted system fixes every cost by equality, so the
  tight certificate certifies an identity over declared constants; the
  existing certificate already carries the same figure (its cost_cap
  minus its residual). A second certificate adds an artifact and a
  manifest hash for no new evidence, and a proven-tier line carrying the
  declared total invites reading it as a bound on what a run costs,
  which it is not (dispatch max_tokens 300, no runtime metering;
  docs/COST_BOUND_DISPLAY_DESIGN.md section 4).
- Revisit trigger: not yet -- if the cost system gains free variables
  (a per-call cost bounded rather than fixed, for example declared token
  ranges), the tightest provable bound stops being an identity and a
  certificate for it would carry information the cap certificate does
  not.

### R6 -- IDE Import through an LLM-written IR and an emitter (S406)

- Idea: an Import button in the IDE. Paste Python, JavaScript or a
  description; a free-tier LLM reached through the runtime's own tiers
  returns a JSON IR under a strict response schema; a deterministic
  emitter writes the NOUS text; the repo parser gates the final bytes;
  a header marks the result as LLM output.
- Searches run: in-session measurement under kill criteria ruled
  before the first call (S406_YIELD_REPORT.py df035768), not a web
  recon. OpenRouter documentation read 2026-10-14 (structured
  outputs, reasoning tokens, key limits). Corpus s406_corpus_v1.jsonl
  ff25253b: 26 items, 13 Python, 7 JavaScript, 6 descriptions.
  V1, the LLM writes NOUS text: parse 2/10 answered, p90 46.8 s.
  V2, IR under json_schema strict with reasoning off, on
  nvidia/nemotron-3-super-120b-a12b:free: parse 24/26, p90 20.8 s,
  2 outputs ran to the token limit on unbounded expression nesting,
  validate 0/24, typecheck 18/24. The google/gemma-4-31b-it:free
  endpoint refused the strict schema (404 under require_parameters).
  Review of 10 seeded items, threshold 6 fair: operator 3/10; a
  second opinion sealed before that review 1/10.
- Rejection reason: violates the honest boundary / weak strategic
  leverage. The wall R2 named is the wall measured here. Constrained
  decoding closed the syntactic gap by construction and left the
  semantic one: a guard written backwards so the program never acts,
  a spend limit of the source dropped without a TODO, local functions
  turned into HTTP calls to hosts the source never names (21 of 28
  URLs), message fields that do not match. Two such programs passed a
  careful human review; the compiled code showed them. A governance
  tool that emits plausible, parse-valid, labelled programs that do
  something else is worse than no import.
- Revisit trigger: not yet, and only on R2's terms: a mechanism that
  closes the semantic gap, judged by criteria that execute (compile
  and run against fixtures), not by reading. Translating declarative
  structure only (souls, messages, routes, numeric limits, URLs, each
  anchored to a verbatim span of the source) and leaving all logic as
  a TODO that quotes the source is a different design: it needs its
  own Innovation Gate and its own kill criteria before any call.
  Anchoring shows where an element came from, not that it is right.

### R7 -- nous-trace: a new package, format and name for signed agent traces over nous-langchain (S431)

<!-- __oi_r7_nous_trace_v1__ -->
- Idea: an open package, nous-trace, extending nous-langchain with four
  objects: an Envelope (cost_cap, allowed_tools, max_ticks, signed by
  the operator before the run), a Trace (a callback shim writing a
  hash-chained log), a Seal (a manifest binding both hashes and a
  Farkas cost proof) and a Verifier (verify_trace_offline.py, PASS or
  FAIL with a reason), so an auditor could check a run "without
  trusting the operator".
- Searches run: NT-GATE-1 r2 (9c0463c4), section 5.2, read
  2026-10-26: IETF draft-emirdag-scitt-ai-agent-execution-01
  (COSE-signed, hash-chained per-agent records; no cost bound; it says
  its tamper evidence is void when operator and custodian are one);
  AgentSystems Notary; Model Witness 0.5.3; TraceSeal; titles only:
  draft-sahu-agent-action-receipts-00, agentproofs, AgentGuard, an
  Apify "Governed Agent Run"; inherited from LC-GATE-1 3.2. Internal:
  trace/SPEC.md ("NOUS-TRACE Specification"), nous_trace.py,
  trace_bridge, core conformance. The read set is bounded, not a
  census; PyPI name availability was not checked.
- Rejection reason: duplicates shipped work. NOUS-TRACE and core
  conformance already hold all four objects: the signed manifest and
  NOUS-TRACE's obligation manifest (Envelope), the recorder and
  NOUS-TRACE's chain and signer (Trace), the conformance certificate
  binding the trace and the manifest's digests (Seal), the offline
  conformance, dossier and VSA verifiers and NOUS-TRACE's reference
  verifier (Verifier). A package of that name would be a third trace
  system under a name that collides with both. Its goal sentence also
  fails the honest boundary: the operator holds every key, runs the
  recorder and declares the numbers, so no design of this shape
  verifies "without trusting the operator"; a hash chain under one
  end-of-run seal adds nothing a signature over the body does not. A
  rejection with the same reason and "never" was drafted on
  2026-08-16 and did not land; this entry is it.
- Revisit trigger: never, for a new trace format, package or name.
  The verifier delta the Gate kept is outside this entry and shipped
  in core: V1 re-derives the cost system offline (8c29ea03), V2
  recomputes the cost obligations from the trace (798c6cfd), V3 gives
  exit classes, a mandatory auditor key and the manifest's signature
  under it (7263d725).

### R8 -- a production clock override (--as-of) for the --smt price freshness rule (S520)

<!-- __s520_r8_as_of_v1__ -->
- Idea: a flag (--as-of DATE), an environment variable or an API
  field that sets the day get_price_for_smt judges a price's age and
  its removed_after at, on the commands that issue evidence (nous
  verify --smt, nous conformance, ledger --source, emit-smt), so that
  an issuance stops depending on the day it runs.
- Searches run: the OBJ1 Innovation Gate, seat S520, 2026-12-18. The
  tree at 1245e7ef: pricing.py (days_since, lifecycle_status),
  smt_emit.emit_smt (a missing day is filled from the wall clock),
  docs/ONE_PRICE_SOURCE_DESIGN.md sections 22.2 and 23.3. The shipped
  table read with the tree's own code: every paid entry refused under
  --smt from 2027-01-25. Container runs of the whole suite with the
  clock at 2027-01-24 and 2027-01-25, and with the table's dates moved
  instead: one test depended on the day. An issued dossier and the demo
  conformance certificate verified offline at 2026-12-18, 2027-01-25
  and 2030-01-01: the same result each time. Outside:
  SOURCE_DATE_EPOCH, Sigstore's checks at a signed time
  (CVE-2024-55655, CVE-2026-48816), RFC 5280's validation time, the
  LiteLLM cost map.
- Rejection reason: violates the honest boundary. The 90-day rule
  exists so that a stale price cannot underwrite a new bound; a day the
  caller sets defeats it (a backdating switch), and nothing binds that
  day to trusted time. Already decided in
  docs/ONE_PRICE_SOURCE_DESIGN.md section 23.3 D4 (S371, "No
  production clock override"); this entry records it here. The deadline
  it was proposed for is met by re-reading the prices by the S405
  procedure.
- Revisit trigger: never, for a day the caller chooses. Separate, and
  still the operator's open decision: section 22.2 D4 (S369), reading
  the day from the signed manifest's timestamp_utc when a dossier is
  built.
