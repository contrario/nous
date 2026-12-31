# Changelog

<!-- __session71_changelog_unreleased_v1__ -->

## [Unreleased]  <!-- __s105_changelog_ladder_v1__ -->


## [19.0.0]  <!-- __s526_changelog_v19_0_0__ -->

### Changed

These refuse what 18.0.0 accepted:

- `nous run --emit-trace` writes no signed trace of a run in which a policy
  ended a cycle, and exits 1. 18.0.0 signed one with no word of the stop,
  because the trace has no event for a policy decision. The same holds for
  `execute_program(..., trace_capture=...)`. The unsigned run log is still
  written and holds the stop; an older trace at the same path is left and
  named.
- A replay event log whose write, flush or fsync failed takes no event after
  it (`EventStoreWriteError`, then `EventStoreError` for every later event).
  Nothing is written again and no number is given out twice. 18.0.0 went on:
  the failed line could be written later, the next event took its number, and
  `nous replay verify` then found the chain broken.
  In a world that records, a soul that meets such a log ends, with a
  critical line that names the file and the reason. It is not a fault to
  mend: no heal rule and no immune engine is given it, for a heartbeat soul,
  a listener or a clone. No sense runs that cannot be recorded, under
  `log_only` too: the policy lets the sense go, and the log does not. Start
  the world again on another path once the cause is gone.
- A log whose last line was cut in a write is not resumed. Keep the file and
  record to another path.

### Fixed

- A `governance.intervention` event that the log did not take is said in a
  log line with the decision and the error: "may not be recorded" when the
  write failed, "not recorded" when the log refused it before writing. It
  was dropped without a word.
- When the end of a cycle cannot be recorded, the error the cycle ended with
  is still the one the runner sees, so a policy's stop is said as a stop.
- A fsync that fails when the log is closed is logged. It was ignored.

### Known, not changed

- A `dream_system` goes on calling its model after its soul has ended, also
  when the soul ended because of a broken log. Stopping the process stops it.
  18.0.0 does the same, by reading.

### Dated

- `greek_tax_advisor.nous`: its cost proof stops on 2027-01-15. It names
  gpt-4o-mini, which the price table refuses from that day, after its
  provider's announced shutdown of 2027-01-14. The file is not changed.

19.0.0 is a major version because it refuses what 18.0.0 accepted: the first
list above. Not covered, as in 18.0.0: `speak`, the JavaScript target, the
API's chat, and a tool that calls a model by itself. The signed trace has no
event for a policy decision.


## [18.0.0]  <!-- __s525_changelog_v18_0_0__ -->

### Changed

These can stop a program that ran on 17.0.0:

- A policy is asked whether or not the run is recorded. 17.0.0 asked only in
  a world with a `replay` block in mode `record`, and never under a
  `topology`. A `block` or `abort_cycle` that was silent now stops. To see
  what a policy would stop, set its action to `log_only` first.
- A blocked `remember` is not written. 17.0.0 raised after the write.
- The model calls of `dream_system`, of `immune_system` and of
  `nous run --mode live` ask the `llm.request` policies, by the provider and
  model of each call. A dry run asks none.
- After a `block` or an `abort_cycle` the cycle ends and the soul wakes at
  its next heartbeat or message. 17.0.0 stopped the soul for good. No heal
  rule and no immune engine receives the stop.
- In a program with policies `cycle_count` counts without a record, so a
  mitosis trigger on it can fire.
- A program that declares policies does not start on a runtime that cannot
  ask them. `run_compiled_with_trace` refuses a run that a policy ended.
- PL010 now says that a stop leaves no event. PL008 is only for a kind that
  is no gate. PL011 is new: a blocking policy without a kind does not stop
  `speak`. Compiling to JavaScript warns that the target asks no policy.

Not covered: `speak`, the JavaScript target, the API's chat, and a tool that
calls a model by itself. The signed trace has no event for a policy decision.

### Fixed

- In a program with policies the recorded old value of `remember x += ...` on
  a list is the value before the write.


## [17.0.0]  <!-- __s524_changelog_v17_0_0__ -->

### Changed

These change what `nous migrate` does or writes:

- It checks its program with the parser and the validator, and that the
  souls are the source's own, before it writes. If a check fails it writes
  nothing and exits 1. 16.0.0 wrote programs that `nous validate` refuses
  and exited 0.
- It does not replace an existing file; `--force` does. The source is never
  the output. A failed migration leaves the output as it was; 16.0.0
  replaced it.
- One YAML or TOML file gives a whole program, with a world. 16.0.0 gave a
  soul alone, which does not validate.
- From Python, `mind` is the model named in the source, or `unknown`.
  16.0.0 wrote a likeness: `gpt-4o-mini` became `gpt-4o`, `gpt-5` became
  `gemini-flash`. A claude model is Tier0A only where the file imports
  `anthropic` and no other provider.
- From Python, a sense is written for a call of the library itself.
  16.0.0 took `cfg.get()` for `http_get`. `HTTPClient` keeps its capitals.
- All tools are written, not the first ten. A temperature up to 2 or a
  max_tokens outside the gene's range is kept and the range opened; a value
  that is no usable number gives the default. Each is said on stderr.
- Top-level keys that are not migrated are named on stderr. A file that
  holds several agents, such as CrewAI's `agents.yaml`, is refused, as is a
  YAML file that is empty or not a mapping.
- A comment, `nous-migration-v1`, keeps the source's model and provider,
  and a warning says when the tier does not fit the provider. A model that
  is a list, that has the shape of a key, or that holds quotes, a tab or
  more than 256 characters becomes `unknown`.

### Security

- A string in a Python source could write souls of its own into the
  program: the default of a memory field was not escaped. The 9.0.0 fix
  (PKG001) covered YAML and TOML only.
- From Python, a string that has the shape of a key, a login in a URL, or a
  name such as `api_key` or `password` is not copied into the program. A
  secret in a field with another name and no known shape still is.

### Fixed

- NOUS imports on pydantic 2.0.0, which its metadata allows, and gives no
  `model_` namespace warning before 2.10.


## [16.0.0]  <!-- __s523_changelog_v16_0_0__ -->

### Changed

These can stop a program that ran on 15.0.0, or change what it does:

- A policy, guard or condition with three or more operands is read whole.
  15.0.0 and earlier kept the first two operands of a `&&` or `||` chain
  and dropped the rest with no error, so a `block` policy written as
  `a || b || c` let the action run when only `c` was true.
- `if ... else` runs one branch. 15.0.0 put both bodies under the `if`.
- A chained comparison such as `0 < x < 10` is refused by the parser.
  15.0.0 checked only its first half. Write `0 < x && x < 10`.
- `sleep 5s` in an instinct or a heal rule lasts five seconds. 15.0.0
  slept five heartbeats. `sleep 5 cycle` in a heal rule counts heartbeats.
- A heartbeat below one second is kept. 15.0.0 raised `500ms` to one
  second, so such a program can now make twice the calls, at twice the cost.
- A `retry` that never succeeds is no longer reported as recovered. When
  its retries are used up a heartbeat soul logs `did not recover` and goes
  on one heartbeat later; 15.0.0 started the next cycle at once, so a soul
  with a dead API called it every second or two. An immune engine is asked
  first. An error no heal rule matches still stops the soul.
- Generated Python differs from 15.0.0 for the same source, so
  `nous conformance verify` on a trace made by 15.0.0 fails its
  codegen_binding check here. Verify it with the version its manifest names.
- A program with an `import` is refused by `nous validate`, `compile`, `run`
  and `verify` (IMP001). 15.0.0 compiled it without the imported file and
  said nothing, even when the file did not exist.
- `nous run` exits 1 when validation refuses the program; it exited 0.
- `nous diff` prices each soul by its model, not by its tier. With no price
  for a model the JSON costs are null, and `--verdict` can answer
  `indeterminate`. `nous verify --materiality-against` then signs nothing.
- `cryptography` up to 51 is accepted (`>=42,<52`). The offline ledger
  verifier still checks Ed25519 signatures only.

### Known limits

- In a program with a `topology` a listener is still not woken by the
  messages sent to it, as in 15.0.0. Validation now warns (TP001).
- `import` works only in `nous watch`, and in `nous build` between files of
  one workspace. An imported file's own world, with its laws and policies,
  is never merged: `nous watch` refuses such an import.
- The five `stdlib` packages name models that have no price here, so a
  runtime built from them is refused.

### Fixed

- `nous watch` keeps the `topology`, `noesis` and custom senses of a program
  that has an import.
- `nous --help` reads the same version as `nous version`.
- The in-process [multi-world runner](docs/MULTIWORLD.md) loads generated
  runtimes and connects qualified sends to matching listeners before startup.
  Regenerate both ends. Unbound sends fail instead of entering a local queue.
  `multiworld` and the five `stdlib` packages are now in the wheel.
- Generated JavaScript passes the wake message to the first matching
  listen, so a listener handles every message, not every second one. It
  clears timed-out waiters. Full channels reject sends. The built-in HTTP
  tools enforce a deadline and report errors to heal. Automatic retries stop
  after a write, send or completed receive.
- A `mind` accepts a dotted model version, such as `gemini-2.5-flash`.
- A dossier anchored in Rekor v2 can carry the signed evidence files
  (materiality, change envelope, trace bundle and the others), and its
  offline verifier checks them.
- `regression_harness.py verify` fails on a file added to or missing from
  the tree, and compiles programs with a replay block.

## [15.0.0]  <!-- __s522_changelog_v15_0_0__ -->

### Changed  <!-- __s522_changelog_breaking_v1__ -->

These can stop a program that ran on 14.0.0, or change what it does:

- A listener acts on every message, not on every second one (see Fixed).
  It runs up to twice as many cycles as on 14.0.0, so its model calls and
  their cost can double.
- Policies: a `block` or `abort_cycle` policy whose signal raises an error
  now stops the action. 14.0.0 skipped the policy and the action went on.
  If the policy engine itself fails, the action stops when such a policy
  is declared for that gate. The error is written to the
  `governance.intervention` event. An error in a policy with any other
  action is written and the action proceeds.
- `nous run --hot` needs Pyflakes, at startup and for every edit. Install
  `nous-lang[hot]` or `nous-lang[all]`.
- Hot reload refuses an edit it cannot apply whole, and the running
  program keeps its souls: changed policies, changed message contracts, a
  changed wake route, changed mitosis registrations, live clones, a
  changed delivery mode and, with a policy declared, recording turned on
  or off. 14.0.0 did not check for these, and dropped a changed policy
  with no error.
- Python generation stops on a `world.config` reference that is missing,
  nested or not a scalar (see Fixed).
- A field declared as `SoulRef` receives the sending soul's name as a
  string when the value is `self` (see Fixed). Regenerate Python output to
  pick this up.
- A supervised local listener checks its budget before it takes a message
  from the queue. A refused check leaves the message in the queue. 14.0.0
  took the message first and dropped it. If the check itself raises, the
  listener stops and waits for an explicit recovery request
  (`listener_status`, `request_listener_recovery`). This holds for a
  listener whose instinct starts with `let x = listen ...` on its one
  source, in a program with no topology, recording or emotions.

### Added  <!-- __s522_changelog_added_v1__ -->

- Validator warnings, never errors, on a blocking policy: PL008, no gate
  stops an action for it; PL009, its signal reads a name its gate does not
  have; PL010, its world does not record.
- `nous verify-coverage` prints `ENFORCEABLE` or `DECLARED ONLY` for each
  blocking policy under its verdict. Verdicts and exit codes are unchanged.
- The `hot` extra, which installs Pyflakes.

### Fixed

- A listener acts on the message that woke it. The runner took one message
  to wake the soul and dropped it, and the instinct's `listen` took the
  next, so a listener acted on every second message. The first `listen` of
  a cycle on the wake channel now gets the message that woke it. This
  holds for Python programs whose channels are local, also when generated
  by an earlier release. A cycle that never reads its message says so in
  the log. <!-- __s522_changelog_wake_message_v1__ -->
- `nous diff --json` emits machine-readable results with or without
  `--verdict`. The pull request report reads the same findings and
  per-cycle estimates. Missing or invalid comparisons fail the check.
  Added and removed files are listed separately from comparisons.

- Python generation resolves declared scalar `world.config` values and
  rejects missing or unsupported references. GateAlpha uses quoted action
  strings, per-row filters and named handler arguments. Deeply nested
  sends can supply a missing wake channel for a single local message type.
- Python message fields declared as `SoulRef` now encode the sending soul's
  instance name when the value is `self`. Clones use their assigned names.
- Hot reload checks generated Python for undefined names before replacing
  live callbacks. Install `nous-lang[hot]` or `nous-lang[all]` to use
  `nous run --hot`. See [hot reload](docs/HOT_RELOAD.md).
- Replay steps over the audit event of a policy that let its action
  proceed. Such a log did not replay on 14.0.0.

### Notes  <!-- __s522_changelog_why_major_v1__ -->

- 15.0.0 is a major version because of the first list above. No command,
  option or module is removed.
- What a policy does not do, in 15.0.0 as before: policies are asked only
  while the run is recorded (`replay` enabled, mode `record`); of the
  three gates only `sense.invoke` stops its action. A memory field is
  written before its policy is asked, and no generated program sends a
  model call through a gate. PL008 and PL010 say so at compile time.
- Listeners that still lose messages, in 15.0.0 as before: with a
  `topology` a listener is not woken by the messages sent to it, and the
  JavaScript target acts on every second one.
- In-process queues are not durable: a restart loses what is queued.
- The price table is 14.0.0's.
- The test floor is 5976; the suite passes 5977.


## [14.0.0]  <!-- __s520_changelog_v14_0_0__ -->

### Added  <!-- __s520_changelog_evidence_report_v1__ -->

- `nous continuity verify --evidence-report`, with `--json`: on a
  passing verify the JSON output gains an `evidence_report` object
  (schema `nous.continuity.evidence.v1-draft`) that gives each link's
  counterparty receipt as `VERIFIED`, `ABSENT`, `EMPTY` or
  `NOT_CHECKED` and reports completeness, freshness and receiver
  acknowledgement as `UNKNOWN`. The flag exits 2 without `--json` or
  with a checkpoint or witness option. Without the flag the output is
  unchanged. (PR #2)

### Changed  <!-- __s520_changelog_d7_reread_v1__ -->

- `pricing/defaults.toml`: seven entries re-verified on 2026-12-21 against
  first-party pages fetched and hashed on the release host:
  `claude-opus-4-7`, `claude-sonnet-4-6`, `claude-haiku-4-5`,
  `deepseek-flash`, `gpt-5-2`, `gpt-4o-mini` and `gemini-3-1-pro`. Every
  rate equals the page; `verified_date` and `notes` change, and each
  entry's notes name the page and its sha256. `gemini-3-1-pro`'s
  `source_url` becomes `https://aistudio.google.com/docs/pricing`, where
  the former address now redirects. Under `--smt` these entries, except
  `gpt-4o-mini` (next item), are refused from 2027-03-22. 13.0.0 refuses
  every paid entry of its table under `--smt` from 2027-01-25 (UTC). The
  canonical pricing digest written into manifests moves from b87b1836 to
  b90b45a8. Design: docs/ONE_PRICE_SOURCE_DESIGN.md section 27 (D520-1 to
  D520-6).
- `gpt-4o-mini` carries `removed_after = "2027-01-14"`. OpenAI's
  deprecations page now lists the alias with the snapshot
  `gpt-4o-mini-2024-07-18` for shutdown on that day. From 2027-01-15
  `--smt` refuses it ("removed on 2027-01-14"), also for the shipped
  `greek_tax_advisor.nous` and `noosphere_migrated.nous`, which name it;
  its listed replacement has no entry in the table (D520-4).
- `tests/test_s405_d8_reread.py`, which pinned the 2026-10-26 read, is
  replaced by `tests/test_s520_d7_reread.py` (D520-5).

### Notes  <!-- __s520_changelog_why_major_v1__ -->

- 14.0.0 is a major version because it refuses what 13.0.0 accepted:
  under `--smt`, from 2027-01-15 to 2027-01-24 (UTC), 13.0.0 prices
  `gpt-4o-mini` and 14.0.0 refuses it as removed. No command, option
  or module is removed.
- A consumer on 13.0.0 that compiles with `--smt` against a paid model
  of the table needs 14.0.0 before 2027-01-25 (UTC).
- Apart from `_version` and `cli_continuity`, no module in the wheel
  changed; of its data files, `pricing/defaults.toml` changed (above).
- The test floor is 5725; the suite passes 5726.


## [13.0.0]  <!-- __s516_changelog_v13_0_0__ -->

### Changed  <!-- __s512_dc6_changelog_changed_v1__ -->

- Runtime conformance certificates are schema 5. Recorded output
  tokens are taken as billed tokens, reasoning included, as OpenAI,
  DeepSeek and Anthropic report them: an event costs input rate x input
  tokens + output rate x output tokens, with no reasoning multiplier,
  and assumption discharge accepts recorded output tokens up to
  max_output_tokens x the multiplier. The static per-call bound (input
  rate x max input + output rate x max output x multiplier) is
  unchanged, and so are the SMT canon and `smt_spec_sha256`. A
  certificate of schema 4 or lower is recomputed under its own rule
  (the multiplier charged on recorded output, discharge against
  max_output_tokens), so certificates already issued verify as before;
  the served v3 offline verifier is unchanged. For a model whose
  multiplier is above 1 (in `pricing/defaults.toml`, deepseek-r1 at
  5.0), a schema 5 certificate reports a lower realized total than
  schema 4 did for the same trace and admits more output per event: a
  run that failed bound_transfer or assumption_discharge under schema 4
  can conform under schema 5. (F17)

### Fixed  <!-- __s512_dc6_changelog_fixed_v1__ -->

- A model name keeps its text. A segment of digits with a leading zero
  was read as a number and lost the zero: `gpt-4o-2024-08-06` became
  `gpt-4o-2024-8-6` and `o3-2025-04-16` became `o3-2025-4-16`, and such
  a name then missed its row in a pricing table. No shipped program and
  no key of `pricing/defaults.toml` holds such a segment. (F5)
- `nous conformance verify` and `nous conformance certify` print all
  eight obligations. `sequence` and `codegen_binding` were not
  printed, so a run that failed either showed six PASS marks above
  `VERDICT: FAIL`. The verdict, the exit codes and the certificate are
  unchanged. (K1)  <!-- __s516_changelog_k1_v1__ -->

### Release process  <!-- __s512_dc6_changelog_release_v1__ -->

- The workflows' actions moved to the first major whose `action.yml`
  runs on Node 24, each pinned by full SHA; `nous-diff.yml`, on a
  pull_request trigger, no longer uses mutable tags, and its checkouts
  keep no credentials. (NP24)

### Notes  <!-- __s516_changelog_why_major_v1__ -->

- 13.0.0 is a major version because a certificate it issues can
  give another verdict for the same trace than 12.0.0 gave: under
  schema 5 (F17, above), for a model whose multiplier is above 1, a
  run that failed bound_transfer or assumption_discharge under
  schema 4 can conform. A certificate of schema 4 or lower verifies
  as it did under 12.0.0.
- A consumer that compares verdicts across versions should read
  `certificate_schema_version`; no command, option or module is
  removed.
- Apart from `_version`, `parser`, `conformance`,
  `conformance_verifier`, `vsa_verifier` (the offline verifier text
  it embeds) and `cli_conformance`, no module in the wheel changed.
- The test floor is 5715; the suite passes 5716.


## [12.0.0]  <!-- __s510_changelog_v12_0_0__ -->

### Changed  <!-- __s510_changelog_changed_v1__ -->

- `nous build-attest-verify` checks a release-VSA directory's
  `index.json` when the directory has an entry of that name: the INDEX
  leg, in the new module `release_index`. It builds the file again and
  accepts it only when the bytes are equal, `emittedAt` aside. The
  inputs are what ROOT 1, ROOT 2 and BINDING verified (the signed VSA
  payload and its sha256, the Rekor v2 bundle and its RFC 3161 time, the
  sha256 of the VSA bytes and of the bundle bytes they read); the
  release version, read from the first VSA subject whose name begins
  `nous_lang-X.Y.Z` (a version below 5.60.1 fails INDEX); the pinned
  key; the key record `release-verifier-key.json` beside the VSA, which
  must equal the canonical record of the pinned key byte for byte; the
  sha256 of `verify_build_vsa_offline.py` beside it, which must be the
  digest `release_index` holds for that version's era; the Rekor
  boundary text it holds for that era; and fixed values (the index
  schema name, the nous-lang.org and PyPI URL prefixes). `emittedAt` is
  taken from the file: its form is checked, not its value (a time a
  year later passes).
- INDEX hashes the VSA read from `build-vsa.intoto.json` and the bundle
  ROOT 2 read: `rekor-v2-bundle.json` when present, else the one
  `nous_lang-*.rekor-v2-bundle.json` in the directory. It does not read
  `nous_lang-<version>.build-vsa.intoto.json`, the version-named bundle
  when `rekor-v2-bundle.json` is present, or any `.sha256` sidecar, and
  it does not check that the bundle read carries the release's version
  in its name: a PASS says nothing about them.
- Where ROOT 1, ROOT 2 and BINDING pass, INDEX `[FAIL]` makes
  `CONVERGENCE: FAIL` and exit 1. The comparison is byte for byte. On
  the 11.0.0 release directory each of these exits 0 under 11.0.0 and 1
  under 12.0.0: `vsaPayloadSha256` set to zeros in `index.json`; the
  same JSON written compactly or with CRLF line endings; a trailing
  newline on `release-verifier-key.json`; a `rekor-v2-bundle.json`
  beside the version-named bundle holding that bundle's JSON with other
  whitespace; `index.json` present without `release-verifier-key.json`
  or without `verify_build_vsa_offline.py`; and an `index.json` that is
  a directory, a FIFO, a dangling symbolic link, or larger than 1 MiB.
  A symbolic link to a regular file is followed.
- With no entry named `index.json` in the directory the leg is
  `[ABSENT]`: the convergence and the exit code are as in 11.0.0.
- The matrix prints the INDEX lines after the other legs: two for
  `[ABSENT]`, three otherwise. In `--json` output, and in the dict
  `verify_convergence()` returns, the top-level key `index_closure` is
  always present (`status` `PASS`, `FAIL` or `ABSENT`, with `detail`,
  `root` and `boundary`), and `legs` gains `index_closure` when
  `index.json` is present, six legs where 11.0.0 had five. The schema
  name is unchanged (`nous.build_attest_verify.v1`); the other keys and
  the five other legs are as in 11.0.0.
- `release_index` holds the verifier digest by era (from 5.60.1, 5.79.0
  and 9.0.0) and the Rekor boundary text by era (from 5.60.1 and
  5.79.0). A later release whose served verifier, Rekor boundary text
  or `index.json` layout changes fails INDEX under a `nous-lang` from
  12.0.0 on that is older than it.
- The 11.0.0 guide fetches `index.json` and the verifier in its step 1.1
  but not the key record, and installs `nous-lang` at the version it
  verifies. Followed for 12.0.0, or run with `nous-lang` 12.0.0 over a
  directory fetched that way, the check exits 1
  (`release-verifier-key.json cannot be opened`).
- On each of the 41 release-VSA directories tracked under `website/`
  (5.60.1 to 11.0.0), 11.0.0 and 12.0.0 both report `CONVERGENCE:
  PASS`, and the INDEX leg passes. Measured offline on the tracked
  bytes, with the Sigstore trust root and TSA chain the 11.0.0 release
  VSA was anchored under. On 2026-12-06,
  `scripts/served_mirror_check.py` on the serving host found the
  deployed files equal to the tracked ones.
- `docs/VERIFYING_A_RELEASE.md`: 1.2 no longer takes the wheel's digest
  from `index.json`; the verifier of 1.3 binds the wheel to the signed
  VSA. 1.3's exit-0 row and a new paragraph say that a bare run checks
  the signature against the key written into the served
  `verify_build_vsa_offline.py`, and give a check that this key equals
  the one in the PyPI wheel (from 5.62.0 on); a party that controls
  the site can replace the VSA and that key together. 1.5 fetches
  `release-verifier-key.json`, and its last paragraph describes the
  INDEX leg. Section 3 and `docs/VSA_CONFORMANCE_VECTORS.md` say that
  v3, run with the key from its own `index.json`, names no signer.
  `docs/RELEASE_INDEX_CLOSURE_DESIGN.md` (new) records the INDEX leg's
  design, decisions D502-1 to D502-9, and the build notes B502-1 to
  B502-6 and B510-1.

### Release process  <!-- __s510_changelog_release_v1__ -->

- `scripts/release.py`'s wheel gate requires `release_index.py` in the
  wheel.
- `scripts/cold_audit.py`'s `release-vsa-rekor` class fetches
  `verify_build_vsa_offline.py` and `release-verifier-key.json` with
  `index.json`, so that a `nous-lang` carrying the INDEX leg can run on
  the served directory.
- Its negative control for the Rekor leg now makes two copies of the
  served directory, both without `index.json`: one with the bundle's
  `log_index` moved by one, one with the low bit of the first byte of
  the first inclusion-proof hash flipped. Each must exit 1 with
  `CONVERGENCE: FAIL` and print `[FAIL]  ROOT 2  rekor v2 Merkle
  inclusion`; the second must name `inclusion root mismatch` in that
  leg's detail. The control had required only exit 1 with
  `CONVERGENCE: FAIL`. Measured offline: on the 11.0.0 directory, with
  `index.json` in the copy, the INDEX leg failed it by itself, so an
  inclusion check that accepted any proof went undetected; on 19 of the
  41 tracked directories a moved index fails at the index range check
  or the proof size check, before the root comparison, so a check
  without that comparison went undetected too (B510-1).

### Notes  <!-- __s510_changelog_why_major_v1__ -->

- 12.0.0 is a major version because it refuses what 11.0.0 accepted:
  where ROOT 1, ROOT 2 and BINDING pass, `nous build-attest-verify`
  exits 1 on a release-VSA directory whose `index.json` is not byte for
  byte the image of the verified inputs, or that has `index.json`
  without the key record or the verifier beside it; 11.0.0 exited 0
  there.
- A script that keeps `index.json` in the directory it passes to
  `build-attest-verify` must also fetch `release-verifier-key.json` and
  `verify_build_vsa_offline.py`, keep them, `index.json`, the VSA and
  the bundle byte for byte as served, and should verify release V with
  `nous-lang` V or later. Without `index.json` the INDEX check does not
  run. A consumer of `--json` or of `verify_convergence()` must accept
  the `index_closure` entries.
- Apart from `_version`, `cli_verify_release` and the new
  `release_index`, no module in the wheel changed.
- The INDEX leg EVIDENCES that `index.json` is the deterministic image
  of the verified VSA payload, the verified Rekor bundle and time, the
  pinned key and a known verifier; `emittedAt` is not evidenced. It
  PROVES nothing.


## [11.0.0]  <!-- __s500_changelog_v11_0_0__ -->

### Changed  <!-- __s500_changelog_changed_v1__ -->

- Five API routes need a configured API key: `POST /v1/skill/export`,
  `GET /v1/superbrain/health`, `GET /v1/superbrain/domains`,
  `POST /v1/superbrain/search` and `POST /v1/webhook/{channel}`. A
  request without `X-API-Key` gets 401 `AUTH003`, a key the server does
  not hold 401 `AUTH001`, and a server with no keys configured answers
  403 `AUTH002` on these routes; request validation (422) and the rate
  limit (429) still answer first. 10.0.0 let a request without a key
  through on them, and any request when no keys were configured. A
  webhook sender must now send `X-API-Key`, including for
  `/v1/webhook/slack`'s `url_verification`. Slack documents its Events
  API requests as carrying `X-Slack-Signature` and
  `X-Slack-Request-Timestamp`, not `X-API-Key`, so that route refuses
  Slack's own requests unless something in front of the API adds the
  key. Neither 10.0.0 nor 11.0.0 reads Slack's signature.
- `POST /v1/chat` and `POST /v1/chat/stream` add the superbrain context
  only for a request with a valid key. The check that selects it reads
  a soul's senses as a mapping, and the soul configurations the API
  builds hold a list, so it does not match today and no reply changes.
  The chat routes' own key check is unchanged.
- `nous_api` loads only the file `NOUS_ENV_FILE` names. With it unset or
  empty, 10.0.0 loaded the `.env` in the directory above the installed
  modules; 11.0.0 loads none. Where 10.0.0 took an API key from that
  `.env`, the API server (`nous_api:app`, the same app as
  `nous_api_server:app`) now refuses to start rather than run with no
  keys: its startup raises `RuntimeError` with a message that names the
  file and holds no value. That is where `NOUS_ENV_FILE` is unset or
  empty, the process environment held no `NOUS_API_KEYS` when `nous_api`
  was imported, and that `.env`, read by python-dotenv with the
  arguments 10.0.0's `load_dotenv` used (`PYTHON_DOTENV_DISABLED`
  honoured, `${VAR}` resolved from the environment first), gives
  `NOUS_API_KEYS` a key after the comma split. Under the same conditions
  it refuses also where that `.env` exists and cannot be read or
  decoded, where 10.0.0 did not start; with `NOUS_API_KEYS` in the
  process environment it starts there, where 10.0.0 did not. Without the
  refusal such a deployment would run with no keys, and every check that
  takes an optional key would admit a request with a wrong key. The
  check runs in the app's lifespan only: under `uvicorn --lifespan off`,
  with the app mounted inside another application, or under an ASGI
  server that does not run the lifespan, it does not run and such a
  deployment starts with no keys. It reads only the `.env` above the
  modules of the running install. Measured with uvicorn 0.54.0, other
  versions not measured: a single process (no `--workers`) exits 3
  ("Application startup failed"); with `--workers 2`, as the
  repository's unit `infra/systemd/nous-api.service.d/99-venv.conf` runs
  it, the parent stops and exits 0, so a supervisor that acts only on a
  failed exit sees a clean stop; with `--reload` the reloader stays up,
  serving nothing, until stopped. Where that `.env` is not
  `/opt/aetherlang_agents/.env`, every other name kept only there is no
  longer loaded: settings the API reads from its environment, such as
  `SLACK_BOT_TOKEN`, `NOUS_CLIENT_CAP`, `NOUS_REPLAY_DIR`,
  `NOUS_TRACE_DIR`, `NOUS_MEMORY_BASE_DIR`, `NOUS_BUDGET_FILE` and
  `NOUS_NOESIS`, fall back to their defaults. Where it is that file (a
  tree directly under `/opt/aetherlang_agents`), `nous_runtime` reads it
  at its first import, after the API has started, with its own line
  reader: the names read before that import are lost (`NOUS_CLIENT_CAP`,
  `NOUS_REPLAY_DIR`), and the others are set as that reader parses them,
  which differs from python-dotenv (for example, an `export ` prefix
  stays in the name, a `${VAR}` stays text, an inline comment stays in
  the value). A `NOUS_ENV_FILE` that names a missing or empty file still
  stops the start. Only `nous_api` loads the file `NOUS_ENV_FILE` names.
- When `NOUS_ENV_FILE` is set, `nous_runtime` no longer reads
  `/opt/aetherlang_agents/.env` at import; when it is unset, it still
  does, and sets only the names the process lacks. A provider key that
  was only in that file is then absent from the process: its runtime
  tier is unavailable, and the chat routes, keyed or not, and the
  webhook chat path, which call only tiers that are available and free,
  lose that tier when it is a free one; any other name kept only in that
  file goes too. A process that sets `NOUS_ENV_FILE` and does not import
  `nous_api`, such as `nous run`, loads neither file, except that a
  program with a `dream_system` soul builds a `DreamEngine`, which reads
  `/opt/aetherlang_agents/.env` whatever `NOUS_ENV_FILE` says, as in
  10.0.0.
- `NousRuntime` loads Noesis only when `NOUS_NOESIS` is exactly `1`.
  10.0.0 tried to import it in each `NousRuntime.think` call until it
  loaded, before the dry-run branch, and logged a warning ("Noesis not
  available") and went on when the import failed. On a host where 10.0.0
  loaded it, `nous run` could return a Noesis answer; 11.0.0 takes the
  dry-run branch or the LLM tiers unless `NOUS_NOESIS=1`. `POST /v1/run`
  calls `think` only in dry-run with `emit_trace`, and its reply never
  carried a `think` answer. In a dry-run, where 10.0.0 recorded a Noesis
  hit, the runtime log and the trace now record an `llm_call`, in the
  signed trace `POST /v1/run` returns too. With `NOUS_NOESIS=1`, a
  failed import or load raises `RuntimeError` ("NOUS_NOESIS=1 but Noesis
  did not load:" and the exception's type) from `think`, and nothing
  half-built is kept: `nous run` exits 1 with `Runtime error:` and that
  text, and `POST /v1/run` in dry-run with `emit_trace` answers 422
  `RUN001`. Noesis is not part of the wheel, so in a wheel install
  `NOUS_NOESIS=1` makes `think` raise. A Noesis answer logs a WARNING
  line without the query's text; the runtime log's `noesis_hit` entry
  still holds the query's first 100 characters. Code compiled from a
  program that declares a `noesis` block imports `noesis_engine` as
  before; `NOUS_NOESIS` does not gate it.
- `PUT /v1/templates/{name}` answers 403 `TPL006` ("templates are
  read-only on this host") when the process cannot write the templates
  directory, before any lint, backup or write. 10.0.0 answered there
  by what it reached first: 200 with `TPL001` for a source that failed
  lint without `force`, 500 `INTERNAL001` for an existing name (its
  backup copy failed), and 500 `TPL002` for a new one.
- `BudgetGuard` takes its file from `NOUS_BUDGET_FILE` when it is set
  and non-empty;
  the default path, `/opt/aetherlang_agents/nous/runtime_budget.json`,
  is unchanged. A save that fails logs one WARNING per guard, naming the
  exception's type; 10.0.0 dropped the failure silently. Where that
  path's directory is missing or not writable, a live `nous run` that
  records a spend now logs that WARNING once, unless `NOUS_BUDGET_FILE`
  names a writable file. A guard reads only its own file, so pointing
  `NOUS_BUDGET_FILE` at a new file starts the day's and month's spend
  at zero.

### Fixed  <!-- __s500_changelog_fixed_v1__ -->

- `nous prices init` finds the price table installed under the
  interpreter's prefix (`<prefix>/pricing/` or
  `<prefix>/share/pricing/`), where a wheel installed into a virtual
  environment puts it. 10.0.0 looked only beside the module and exited 2
  on such an install. A `pip install --user` puts the table under the
  user base, not the prefix, and `nous prices init` still exits 2 there.
- `nous compile` prints `undefined-name gate SKIPPED (pyflakes not
  installed)` when pyflakes is absent; 10.0.0 printed `PASS` although
  the gate had not run.
- The README's quick start installs `nous-lang[smt]` and uses the
  template `cost_cap_emit_demo`. The 10.0.0 quick start used
  `cost_cap_basic`, which declares no `max_ticks`: its `verify --smt`
  step exited 3 and its `dossier` step exited 1.

### Release process  <!-- __s500_changelog_release_v1__ -->

- In `release.py --build`, phase 8 installs the built wheel with
  `[smt]`. Phase 9 then runs the
  README quick start's `nous` steps up to its first optional step
  (`prices init`, `templates extract`, `verify --smt`, `dossier`)
  against the installed console script (`scripts/check_quickstart.py`),
  in a temporary work directory with a temporary HOME beside it. A step
  stops the release when it exits non-zero or when its output check
  fails: no `nous_prices.toml` after `prices init`, no `PROVEN:` line
  from `verify --smt`, no dossier directory holding `manifest.json`
  after `dossier`. When a step uses `--smt`, the quick start's
  `pip install` line must name `nous-lang[smt]` or `nous-lang[all]`;
  that line is checked, not run.
- `scripts/cold_audit.py` runs a fifth class, `release-vsa-rekor`: the
  Rekor leg of `docs/VERIFYING_A_RELEASE.md` Section 1.5 (new), with a
  negative control. It and the `release-vsa` class check that
  `index.json`'s payload digest and wheel equal the release VSA's. The
  new class installs `nous-lang` at the audited version and
  `sigstore==4.3.0` from PyPI into a fresh venv and updates the
  Sigstore trust root from its TUF repository; without that network it
  fails, and the run exits 1.

### Notes  <!-- __s500_changelog_why_major_v1__ -->

- 11.0.0 is a major version because it refuses or changes behaviour
  10.0.0 accepted: the five routes refuse a request without a key, and
  every request when no keys are configured; `nous_api` no longer reads
  the `.env` above the installed modules, and the API server refuses
  to start where 10.0.0 took its API keys from that file (where the
  server runs the app's lifespan); `nous_runtime`
  no longer merges `/opt/aetherlang_agents/.env` into a process that
  sets `NOUS_ENV_FILE`; and `NousRuntime` runs without Noesis unless
  `NOUS_NOESIS=1`, and raises when that is set and Noesis does not
  load. A client of those routes must send a configured key. An API
  deployment that relied on that `.env` must put every name it kept
  there, `NOUS_API_KEYS` and the provider keys included, in a file of
  the API's own that `NOUS_ENV_FILE` names, or in the process
  environment. An API deployment that already sets `NOUS_ENV_FILE` and
  kept names only in `/opt/aetherlang_agents/.env` must move them into
  the file `NOUS_ENV_FILE` names. A deployment that used Noesis through
  `NousRuntime` must set `NOUS_NOESIS=1`.


## [10.0.0]  <!-- __s485_changelog_v10_0_0__ -->

### Security  <!-- __s485_changelog_security_v1__ -->

- When `mint_release_vsa.py` runs as root, it checks the code it is
  about to load: owned by root and not writable by group or other (what
  this does not cover is under Known limits). The check runs at import,
  after the standard-library imports at the top of the file and before
  `import build_vsa`. It refuses unless the interpreter runs with `-I`
  and `-B`; removes setuptools' editable-install finders and hooks, and
  refuses if another hook naming an editable install is left; refuses
  unless the script, each `sys.path` entry (a missing one by its nearest
  existing ancestor), each `.pth` file of a site directory and each
  module already loaded are owned by root and not writable by group or
  other, along their lexical and resolved paths (a sticky ancestor such
  as /tmp is accepted, a symlink's own mode is not read); puts its own
  directory first; and installs a finder first on `sys.meta_path` that
  checks each later module's origin, cache and search locations before
  it runs. `mint` and `anchor` first import, through that finder, a
  fixed list of the modules the file imports later (one that cannot be
  imported refuses), then check again: `mint` before the seed is read,
  before its first write and before the ROOT-1 child; `anchor` before
  the network. A refusal prints `MINT REFUSED:` or `ANCHOR REFUSED:`
  with the reason and exits 2, also when the refused import is
  `build_vsa` or one of its own, at the top of the file. The finder
  keeps each refusal, so one a library catches is not lost: the next
  check refuses on it; a `mint` or `anchor` command that ends after it,
  by an exception, a `SystemExit` or a normal return, exits 2 with a
  REFUSED line that names the kept refusals (when the run stops on a
  refused import, the line names that import only, not refusals kept
  before it); a `KeyboardInterrupt` keeps its own exit. Argument parsing
  and `--help` run before the command and are not covered. For any other
  euid the check does nothing.
- For a root run, the mint's output and work directories and the
  anchor's `--dir` must be owned by root and not writable by group or
  other, and so must the parent of each; a sticky direct parent such as
  /tmp is refused, since the anchor journal is the directory's sibling
  (a sticky directory higher up is accepted). The mint makes them when
  absent. 9.0.0 used any existing directory. In a container probe, root
  ran a script the way the ROOT-1 child runs the verifier, in a
  directory another user had made first in /tmp; that user's `json.py`
  ran with euid 0.
- The ROOT-1 child of `mint` gets PATH=/usr/sbin:/usr/bin:/sbin:/bin and
  LANG=C.UTF-8 only, for every euid.
- Steps 4 and 5 that `scripts/release.py` prints run the mint as
  `python3 -I -B` from a root-owned copy staged from the tag, with
  `/root/nous-vsa/X.Y.Z` as the directory (9.0.0 printed `/tmp/vsaX`).
- In a container fixture (Python 3.13; Server A runs 3.12), run as root
  with `-I -B` from a root-owned copy, 9.0.0's mint imported `build_vsa`
  from an editable install's tree owned by another user (a one-module
  stand-in tree, installed editable in a venv).

### Changed  <!-- __s485_changelog_changed_v1__ -->

- `nous build-attest-verify` reads a release-vsa directory's files under
  the names it is served with. When `rekor-v2-bundle.json` is absent it
  reads the one `nous_lang-*.rekor-v2-bundle.json` in the directory (the
  version in that name is not compared with the VSA's; the binding leg
  compares the digests) and refuses more than one, exit 2. When
  `tsa_chain.pem` is absent, `load_pins` takes the TSA roots from the
  last certificate of each `timestampAuthorities` chain in
  `trusted_root.json`. `trusted_root.json` is still needed, in the
  directory or in `--pins-dir`. On the 12 files of 9.0.0's served
  directory and no pins, 9.0.0 exited 2 (the bundle not found) and
  10.0.0 exits 1 (FAIL, `trusted_root.json` not found). Pins without
  `tsa_chain.pem`, FAIL in 9.0.0, can now PASS.
- `rekor_v2_offline.load_pins(pins_dir, origin=None)`: with an origin,
  the Rekor v2 key is the PKIX_ED25519 tlog whose `baseUrl` host is that
  origin, and none or more than one such tlog is refused; with no
  origin, more than one PKIX_ED25519 tlog is refused. 9.0.0 took the
  last PKIX_ED25519 tlog: with a second one after log2025-1 in the
  trusted root, the valid 9.0.0 anchor read FAIL, and now PASSes
  (measured on a synthetic root; 8.0.0's anchor is on the same log, not
  measured). Sigstore's production root, as of 2026-11-18, lists one
  such tlog. `nous build-attest-verify` passes the bundle's checkpoint
  origin.

### Release process  <!-- __s485_changelog_release_v1__ -->

- The sdist is rewritten after the build, as PAX: member names sorted;
  every mtime and the gzip time the build's epoch; uid and gid 0; no
  owner names; modes 644 or 755. The epoch is SOURCE_DATE_EPOCH when it
  is ASCII digits, else the commit's time; the build prints which. A
  link or any member that is not a file or a directory, a duplicate
  name, or an absolute or `..` name stops the release. The release
  prints the sdist's content digest (the members' names, types and
  bytes), the archive's identity across hosts; the .tar.gz bytes still
  depend on the build host's deflate library. The wheel is not
  rewritten.
- The release's claim-boundary gate (phase 5b) and the deploy gate run
  the commit's own `scripts/claim_lint.py` and `claims.toml` over an
  export of the commit, with the commit as its `--anchor`, not over the
  working tree. The deploy, dry run included, refuses (exit 2) when
  rsync would serve a file git does not track or when that list cannot
  be made.
- In `claims.toml`'s `exclude_dirs` a leading `/` names a directory from
  the root only; `examples` became `/examples`, so
  website/examples/index.html is now linted. An entry that is empty, `/`
  or ends in `/` is a CONFIG ERROR, exit 2.

### Known limits  <!-- __s485_changelog_known_limits_v1__ -->

- Run as root without `-I`, the mint's standard-library imports come
  before the check: a module planted beside a copy of the script runs
  before the refusal. Run it with `-I -B` as step 4 prints.
- A `.pth` file's code runs at interpreter start, as root, before the
  check. The check refuses a `.pth` not owned by root or that group or
  other can write, but code that has already run can change what the
  check reads. A root-owned `.pth` that only root can write is accepted;
  its contents are not inspected.
- The ROOT-1 child runs the verifier as a stranger would,
  `sys.executable` without `-I -B`, with the output directory first on
  its `sys.path` and, without `-I`, root's user site and its `.pth`
  files, which the parent, run with `-I`, did not check; the guard does
  not run in it. For a root run that directory is checked as above, not
  the files in it. Nor does the guard check data files: the signing key
  and the pins directory.
- A refusal after the mint's first write leaves the files already
  written in the work and output directories; nothing removes them. An
  anchor run that exits 2 on a kept refusal after its Rekor POST leaves
  the log entry, which cannot be withdrawn, and the files it wrote. A
  kept refusal turns the command's own exit code, 0 or 1, into 2.
- Importing `mint_release_vsa` as root without `-I -B` exits 2, as
  running it does.
- The validFor windows of the trusted root's tlogs and TSA are not
  checked.

### Notes  <!-- __s485_changelog_why_major_v1__ -->

- 10.0.0 is a major version because it refuses or changes behaviour
  9.0.0 accepted: `mint_release_vsa.py` run as root refuses unless it
  runs as `python3 -I -B`, refuses an environment in which a file it
  loads, or a path it searches, is writable by another principal (except
  as listed under Known limits), and refuses a bundle directory or
  direct parent that is not root-owned or that group or other can write,
  /tmp included; `load_pins` refuses a trusted root with more than one
  PKIX_ED25519 tlog for the checkpoint origin, or with more than one and
  no origin named; and `nous build-attest-verify` on a served directory
  without pins exits 1 where 9.0.0 exited 2. A root invocation of the
  mint must be `python3 -I -B` from a root-owned copy, with its
  directory under a root-only parent such as /root; a caller of
  `load_pins` whose root lists several Rekor v2 shards must pass the
  origin; a script that reads that exit code must change.


## [9.0.0]  <!-- __s481_changelog_v9_0_0__ -->

### Changed  <!-- __an_gate1_d4_changelog_v1__ -->

- The verifier texts and the five named installed paths refuse a JSON
  input with a duplicate member name at any depth, a NaN, Infinity or
  -Infinity token, bytes that are not UTF-8, or a UTF-8 byte order
  mark (RFC 8259 8.1, RFC 7493 2.1). The texts: the seven dossier
  `verify_offline.py` templates, the chain-net and gap-witness
  verifiers, the two verifiers offline_verifier_builder.py emits,
  `verify_conformance_offline.py`, `verify_vsa_offline.py`, the
  `verify_ndec.py` a .ndec carries, and the build-VSA, provenance,
  continuity, Annex IV and three adapter verifiers. The installed
  paths: `nous ndec verify` (and `nous verify` on an .ndec),
  `nous conformance verify`, `nous continuity verify`,
  `nous verify-cost` and `nous build-attest-verify`. A refusal names
  the file and exits 1 (`CLASS: INTEGRITY` where the text prints a
  class); a refused token or encoding is said to be not by itself
  evidence of tampering. This is not all verification:
  `conformance.verify_certificate_from_json` (POST
  /v1/verify-conformance) parses the certificate leniently (its Rekor
  v2 leaf is strict), and
  `continuity_ledger.verify_authorization_receipt` and
  `annex_iv_map.verify_annex_iv_map` parse leniently. [8.0.0]'s Known
  limit that these files are read with `json.loads` no longer holds
  for these texts and paths; it holds for the frozen served verifiers.
- `nous verify-cost`, `nous conformance verify` and
  `nous build-attest-verify` exited 2, or ended in a traceback, on
  some files that did not decode or parse; a refused file now exits 1.
- `nous ndec verify --registry`: a registry file or registry Rekor
  leaf that the strict parse refuses exits 1, with or without
  `--strict-canonical`. 8.0.0 read such a file leniently or, if it did
  not decode, printed a NOTE and did not consult it.
- `nous conformance verify` on a tee_attested trace: the vendor
  response body and each stream chunk are parsed strictly, and a
  refused chunk fails the verify; 8.0.0 skipped a chunk that did not
  parse.
- trace/reference/verifier.py, the NOUS-TRACE reference verifier,
  refuses such input in its Rekor leaf and pinned log keys and reports
  `INVALID(STRICT_JSON)`, exit 20; its other reads are not strict.
- `verify_vsa_offline.py` says the input attestations bind the
  canonical bodies of manifest, trace and certificate; the ndec
  docstring says the registry evidences, not proves.

- The strict JSON region (every offline verifier text, the reference
  verifier, the installed paths and the two public verification
  routes) also refuses a number whose value is not finite in a double
  (1e400, which read as infinity), an unpaired surrogate or a
  noncharacter in a string or a member name (RFC 7493 2.1, 2.2), and
  nesting deeper than 128, by name; before, a signed infinity refused
  as `Infinity` passed as `1e400`, and a deep input ended in an
  unnamed recursion error (S7). An input 8.0.0 read may now be
  refused; none of the 300 tracked JSON files is. A refusal is not by
  itself evidence of tampering. <!-- __an_js_s7_changelog_v1__ -->

- The writers that sign or hash JSON read those bytes through the
  verifiers' strict JSON region first and refuse what a verifier would
  refuse: the signing writers, the cost Farkas certificates, the ndec
  manifest body, the checkpoint leaf set and budget sidecar, and the
  remedy proof. A refused CLI writer prints `REFUSED: <reason>` and
  exits 1. `nous dossier` builds in a staging directory beside the
  output and renames it onto the output only after every step; with
  `--annex-iv-map` it reads the input manifest's body strictly before
  it checks the signature or writes anything (S7b).
  <!-- __s481_changelog_s7b_writers_v1__ -->
- The gap witness issuer, `cli_verify.cmd_verify` with `gap_witness`
  set, refuses, before any key, signature or file, a gap witness its
  own emitted offline verifier would refuse, with `REFUSED: <reason>`,
  return 1. 8.0.0 signed a threshold carrying a NOUS comment, and the
  emitted verifier exited INTEGRITY on it. The `nous` command does not
  register `--gap-witness`; only `cli_verify.build_verify_parser`
  declares it, in 8.0.0 as now.
  <!-- __s481_changelog_s7b_writers_v1__ -->
- The dossier verifier texts' Requires lines no longer say "author
  signature" (they check the manifest's signature under the key it
  carries), and the lines they print for sidecar evidence say "bound
  to the manifest", not "authenticated"; `nous verify-cost` says it
  does not check the manifest's signature. Only strings change: no
  exit code or verdict changes.
  <!-- __s481_changelog_signer_wording_v1__ -->
- API deadlines: compile, verify, run, diff and the skill export share
  one budget pool. A request whose work never started is answered 503
  BUSY001 to BUSY005 with Retry-After, and its work does not run; one
  whose work started and overran is answered 503 TIMEOUT001 to
  TIMEOUT005 with `work_started` true. 8.0.0 answered compile,
  verify, run and the export 408 (run and the export both TIMEOUT003)
  and diff 504 with no code; run is now TIMEOUT004 and diff
  TIMEOUT005. Chat's CHAT004 is 503 (8.0.0: 504). The export's Rekor
  step begins only with at least 40 s of its budget left, else 503
  REKOR_DEADLINE. No deadline answers 408, 502 or 504.
  <!-- __s481_changelog_api_v1__ -->
- API per-client cap: one client key holds at most max(2, pool // 4)
  of the budget pool's slots at once; a key at its cap is answered 429
  CAP001 to CAP005 before the admission wait, with Retry-After 5 and
  the RateLimit-Policy and RateLimit fields of
  draft-ietf-httpapi-ratelimit-headers-11 (an Internet-Draft); its work
  does not start. Loopback is exempt. `NOUS_CLIENT_CAP` sets the cap at
  import; 0 turns it off. docs/API_CLIENT_CAP.md.
  <!-- __s481_changelog_api_v1__ -->
- API RATE001: a route's per-minute limit answers 429 RATE001 with
  Retry-After, the seconds until the limiter's window for that key
  resets, and the same RateLimit fields; the body keeps `error` and
  `code` and adds `error_id`, `retry_after`, `limit`, `scope` and
  `work_started`. A limit is keyed by its route: 8.0.0 kept one bucket
  per URL for a route with a path parameter. docs/API_RATE001.md.
  <!-- __s481_changelog_api_v1__ -->
- `POST /v1/skill/export` answers a client's input 422 SKILLEXPORT001,
  a writer's strict JSON refusal 422 STRICT_JSON_REFUSED with
  `REFUSED: <reason>`, and any other failure 500 SKILLEXPORT500 with an
  `error_id` the server's log also holds; no reply carries a server
  path, an exception's text or a library URL. 8.0.0 answered a failure
  not from Rekor or its timeout 422 SKILLEXPORT001 with the exception's
  text. A request body FastAPI refuses is answered 422 on every route,
  also when it echoes a lone surrogate, which 8.0.0 answered "Internal
  server error", INTERNAL001. docs/SKILL_EXPORT.md.
  <!-- __s481_changelog_api_v1__ -->

### Security  <!-- __xf5_xd2_pins_v1__ -->

- `nous conformance verify` and `nous conformance certify` check the
  manifest's Ed25519 signature under the key it carries; one that does
  not verify is INTEGRITY, exit 1, and certify signs nothing. Before,
  neither checked it (X-F5).
- Both take `--expect-signer BASE64`, the trace's signer, and
  `--expect-manifest-signer BASE64`, else the same key: the offline
  verifier's flags. Another signer is INTEGRITY, exit 1. A PASS with
  them evidences signing by the holder of each key; who holds it is
  established out of band.
- Without them both print one more line, `signers NOT PINNED`: each
  signature was checked only under the key its file carries.
- `parse_manifest_json` and `parse_manifest_json_with_anchor` read
  `safety_margin_pct`, which the manifest signs. A manifest signed
  with `--smt-margin` above 0 failed its signature check after
  parsing, and `nous dossier` refused it (FG-S427-A, cf9acb15).

- The conformance verifier texts, `verify_conformance_offline.py` and
  the Rekor v2-anchored one, give OUTSIDE (exit 3) when the
  manifest's solver verdict is not `proven`, as the dossier
  verifiers do; integrity checks still come first. [8.0.0] said
  OUTSIDE covers signed evidence whose verdict is not proven, in each
  verifier; these two gave PASS for a conformant certificate over a
  manifest whose cost bound Z3 refuted (XD-5, FG-S427-C).
  <!-- __xd5_outside_changelog_v1__ -->
- `nous conformance verify` and `certify` print one more line,
  `solver verdict`, when that verdict is not `proven`; their exit
  codes and the certificate are unchanged.
- `nous vsa emit` refuses, exit 2, a manifest whose solver verdict is
  not `proven` (refuted, unknown, or none recorded), before it creates
  a key or writes a file; it signed a PASSED VSA over a cost bound Z3
  refuted (XD-5, FG-S427-D). The VSA policy, the VSA verifier text and
  the served vectors are unchanged.
  <!-- __xd5_vsa_emit_changelog_v1__ -->
- `POST /v1/verify-dossier` with a policy answers `verify-dossier/v3`:
  a ninth check, `solver_verdict`, and a third verdict, OUTSIDE, where
  ACCEPT was given over a manifest whose solver verdict is not `proven`
  (refuted or unknown); integrity and policy failures stay REJECT. The
  V1 response (no policy) is unchanged. `POST /v1/verify-conformance`
  and `conformance.verify_certificate_from_json` answer
  `verify-conformance/v2`: the manifest's Ed25519 signature is checked
  when a manifest is given (`manifest_signature`, under the new
  optional `expected_manifest_signer_b64`, else under the key it
  carries), `solver_verdict` names its verdict, and OUTSIDE takes the
  place of PASS for a manifest not `proven`. Both endpoints gave ACCEPT
  and PASS over a manifest whose cost bound Z3 refuted (API Gate,
  APIG-K0, FG-S427-F). verify.html and ide.html paint OUTSIDE neither
  green nor red and read both dossier spec versions.
  <!-- __apig_outside_changelog_v1__ -->
- A pricing table with a negative price, multiplier or hourly cost is
  refused when it loads: `nous verify --smt --prices` exits 3 and
  writes no manifest, and `nous dossier` finds no table matching the
  manifest. `emit_smt` refuses one too (EmitError), for a table built
  without that check. Before, the table loaded, the spec asserted a
  negative per-call cost and a per-call cost of at least 0 together,
  and the run came out `proven` at any cap (FG-S427-I).
- `nous dossier` now carries `pricing.canonical.json`, as
  `nous dossier-spec` already did: the bytes whose sha256 the manifest
  signs as `pricing_sha256`. Every dossier verifier template checks it
  on the line after its source check: no `pricing_sha256` in the
  manifest, the file missing, another sha256, or a price that is not a
  finite number >= 0 is INTEGRITY, exit 1. Before, no verifier read
  the carried pricing or bound it to the manifest. The templates'
  digests change (ndec's canonical set follows; the verifier-digest
  registry gains them at the next publish). Dossiers already issued
  keep their verifier text.
  <!-- __fg_s427_i_changelog_v1__ -->

- `/v1/verify-conformance` and `/v1/verify-dossier` read the
  certificate, trace and manifest text through the offline verifiers'
  strict JSON parse before any other check (APIS-1). A duplicate member
  name at any depth, a NaN, Infinity or -Infinity token, bytes that are
  not UTF-8 or a byte order mark is MALFORMED from verify-conformance,
  and from verify-dossier a failed `manifest_well_formed` (REJECT) or,
  without a policy, `signature_ok` false with a `parse_error`; each
  error is the strict parse's message. Before, the last duplicate won
  and NaN was read, so a route could answer PASS or ACCEPT over bytes
  the offline verifier refuses. The spec versions are unchanged. A
  refusal is not by itself evidence of tampering.
  <!-- __apis1_strict_changelog_v1__ -->

- `nous migrate` writes a YAML value into the .nous source only when
  it is a NOUS name (agent_id, tools, model, world), and turns CR and
  LF in the source comment into spaces. Before, a crafted tool name
  made a program that parses with an extra soul (PKG001).
  <!-- __s481_changelog_pkg001_v1__ -->

### Fixed  <!-- __s481_changelog_pkg001_v1__ -->

- The wheel ships `aevolver` and `nous_migrate_config`, which
  `nous evolve` and `nous migrate` import. On 8.0.0's wheel both
  commands fail with ModuleNotFoundError. The migrator's module is
  `nous_migrate_config`, because sqlalchemy-migrate owns the import
  name `migrate` (PKG001, FG-S349-Q).

### Known limits  <!-- __an_gate1_d4_known_limits_v1__ -->

- The library functions behind those routes,
  `conformance.verify_certificate_from_json` and
  `manifest.parse_manifest_json` with its anchored forms, still parse
  leniently; the routes read strictly before calling them. The routes
  share the strict parse's own limits listed here.
  <!-- __apis1_strict_changelog_v1__ -->
- An integer beyond 2**53 - 1 is not refused; a reader that holds only
  doubles reads it differently (RFC 7493 2.2). A number that underflows
  (1e-400) reads as zero. <!-- __an_js_s7_changelog_v1__ -->

- An .ndec built before this release is refused under
  `--strict-canonical` without the verifier-digest registry; with the
  served registry it is confirmed at the logged tier.
- An honest vendor response body with a duplicate member, a
  non-finite token, a byte order mark or bytes that are not UTF-8
  fails `nous conformance verify`, exit 1. None has been observed.
- A signed input in UTF-16, UTF-32 or with a byte order mark, which
  8.0.0 read, now fails; a counterparty receipt is one such input.
- Some files are decoded by their reader before the strict parse (the
  trace bundle's files, read in text mode, and a pinned Rekor log keys
  file): one that is not UTF-8 fails with the reader's own error, not
  the named refusal.
- `nous verify-cost --manifest M` checks that M names the
  certificate's sha256; it checks no signature on M (stated in
  [7.0.0], not in [8.0.0]; still so).
- `nous build-attest-verify` without `--pins-dir` reads
  trusted_root.json and tsa_chain.pem from the bundle under
  verification, so the log key and the TSA roots of ROOT 2 come from
  that bundle.
- An .ndec whose zip carries a member name twice passes
  `nous ndec verify`; the last member of that name is the one
  verified.

### Notes  <!-- __s481_changelog_why_major_v1__ -->

- 9.0.0 is a major version because it refuses or changes behaviour
  8.0.0 accepted: the offline verifier texts, the reference verifier,
  five installed paths and the two public verification routes refuse
  JSON 8.0.0 read; `nous conformance verify` and `certify` check the
  manifest's signature; the conformance verifier texts and both
  verification routes give OUTSIDE where they gave PASS or ACCEPT over
  a manifest whose solver verdict is not `proven`, and `nous vsa emit`
  refuses such a manifest; a negative price is refused; the dossier
  templates require `pricing.canonical.json`; the writers refuse what
  a verifier would refuse; and the API answers a deadline 503 where
  8.0.0 answered 408 or 504, renumbers run's timeout TIMEOUT004, and
  answers a client at its cap 429. A script that reads these exit
  codes, response versions or status codes must change.


## [8.0.0]  <!-- __s431_changelog_v8_0_0__ -->

### Changed  <!-- __s431_changelog_exit_classes_v1__ -->

- Every offline verifier NOUS emits takes the signer's key from the
  auditor and gives no PASS without it: the seven dossier
  `verify_offline.py` templates, the chain-net and gap-witness
  verifiers, the anchored dossier and conformance verifiers that
  offline_verifier_builder.py emits, the unanchored
  `verify_conformance_offline.py`, the VSA verifier
  `verify_vsa_offline.py`, and the `verify_ndec.py` a .ndec carries.
  `--expect-signer BASE64`, the raw Ed25519 public key taken out of
  band, is required; without it the verifier exits 2. The signature
  under review must verify under that key, or the verifier exits 1.
  The conformance verifiers take `--expect-manifest-signer` for a
  manifest signed by a second key (7263d72, NT-GATE-1 V3).
- Exit classes, the same in each of these verifiers: 0 PASS, 1
  INTEGRITY, 2 ENVIRONMENT, 3 OUTSIDE, and the last line on stdout is
  `CLASS: <name>`. OUTSIDE is signed evidence whose verdict is not
  proven, or a certificate that is not conformant. 7.0.0 passed a
  dossier whose signed manifest says refuted with exit 0, and gave a
  non-conformant certificate the same exit 1 as tampered bytes.
  Integrity is decided before OUTSIDE, checks spliced in at build time
  included. A missing or broken dependency is 2 (7263d72).
- The documented commands run the verifiers isolated, for example
  `python3 -I verify_offline.py --expect-signer <key>`. Without `-I`,
  a module placed beside the verifier runs in place of the standard
  library (7263d72).
- `nous ndec verify` takes `--expect-signer` and exits 2 without it.
  The predicate's signer and keyid must match the key, both digests
  must be 64 hex characters, the carried verifier runs with
  `python -I -B`, and a manifest whose verdict is not proven exits 3.
  Before, it checked the envelope under the key the predicate names
  and passed a .ndec with no key from the auditor (7263d72).
- `nous vsa verify` passes its pin to the VSA verifier and runs it
  isolated. The VSA verifier checks the DSSE envelope under the
  auditor's key, requires a shipped key to equal it, exits 1 when a
  registry does not resolve, and recomputes the cost obligations from
  trace.json (7263d72).
- Every offline verifier that grades `cost.farkas.json` re-derives the
  cost system before it grades: it binds the spec canon to the
  manifest's signed `smt_spec_sha256`, compares cap, ticks and margin
  with the manifest, requires the certificate's constraints to equal
  the re-derived system, and only then checks the multipliers. A
  missing canon is refused. Dossiers ship `spec.canon`;
  `nous conformance certify` embeds `obligations_canon` when the
  manifest declares a cost proof; `nous vsa emit` refuses a cost leg
  that the leg rejects (8c29ea0, NT-GATE-1 V1).
- Both offline conformance verifiers recompute binding, surface,
  assumption discharge and bound transfer from trace.json and the
  certificate's spec canon, and compare them with the recorded values;
  a disagreement exits 1. Where they recompute, trace.json is read
  strictly: UTF-8, size and depth caps, and duplicate keys, NaN and
  floats refused. `authorization_ok` and `sequence_ok` remain the
  certificate's recorded values and are printed as NOT RECOMPUTED, as
  are the obligations of a certificate without a canon (798c6cf,
  NT-GATE-1 V2).
- `nous verify --smt` prints a proven cost bound with its condition:
  the line ends "for every admissible execution, at the declared token
  estimates and prices." where it ended "across all execution paths.".
  The Farkas certificate holds at the declared token estimates and
  prices; it does not show that a run keeps to them, which the signed
  trace evidences (71dece6, N10).
- Server side, not in the package: scripts/deploy_website.sh and
  scripts/served_mirror_check.py skip `__pycache__/` and `*.pyc`
  (7263d72).

### Added  <!-- __s431_changelog_vectors_v1__ -->

- VSA conformance vectors v2 (8c29ea0) and v3 (7263d72) under
  `https://nous-lang.org/.well-known/nous/vsa-vectors/`. v3's verifier
  takes `--expect-signer` with the key its index names; v1 is frozen
  as published, and the v1 and v2 verifiers read no arguments.

### Known limits  <!-- __s431_changelog_known_limits_v1__ -->

- A verifier prints its VERDICT lines before the checks spliced in at
  build time run; the `CLASS:` line is the result.
- An ENVIRONMENT exit stops the run: a coverage dossier verified
  without z3 exits 2 before its later checks run.
- The anchored Rekor v2 dossier verifier cannot take a spliced check.
- The envelope payload, the manifest, the certificate and the Farkas
  files are read with `json.loads`, which keeps the last of duplicate
  keys; only trace.json, where obligations are recomputed, is read
  strictly.
- The demo zips on website/lending.html carry dossier verifiers
  emitted before 8.0.0.

### Notes  <!-- __s431_changelog_why_major_v1__ -->

- 8.0.0 is a major version because it refuses or changes behaviour
  7.0.0 accepted: no offline verifier gives PASS without
  `--expect-signer`, where 7.0.0's dossier and VSA verifiers passed
  without a key from the auditor; a refuted dossier or a
  non-conformant certificate exits 3; `nous ndec verify` needs the
  key; a cost certificate whose constraints differ from the system the
  spec canon gives is refused; a conformance certificate whose
  recorded obligations disagree with trace.json exits 1; and the
  proven line of `nous verify --smt` changes text. A script that reads
  these exit codes or that line must change.


## [7.0.0]  <!-- __s405_changelog_v7_0_0__ -->

### Removed  <!-- __s405_changelog_removed_v1__ -->

- The `telegram` channel of `POST /v1/webhook/{channel}` (3ee4bae,
  S407-C). It answers as an unknown channel. Its handler, its world map
  and the server's only read of `TELEGRAM_BOT_TOKEN` are removed.
  Telegram updates go to nous-bot, which polls on its own token and
  calls no NOUS route.
- `callback_url` on the `generic`, `n8n`, `zapier` and `make` channels
  of `POST /v1/webhook/{channel}` (decfbfc, S407-D). A payload that
  carries the field, even empty or null, is answered 400 with code
  `WH002` before any model call; without it the channel answers as
  before and the reply stays in the response. Before, the server posted
  the chat result to the URL the caller named, with no check of scheme
  or host, and returned the error text of that post to the caller.

### Security  <!-- __s405_changelog_security_v1__ -->

- `POST /v1/chat`, `POST /v1/chat/stream` and the chat path of
  `POST /v1/webhook/{channel}` call only runtime tiers that are
  available and free, with or without a key (062fb65, FG-S406-B).
  Before, when the free tiers failed, these loops went on to a paid
  tier, and no spend check ran on that path. A tier whose price does
  not resolve to free is skipped, so a pricing failure fails closed.
- Replay logs are names inside `NOUS_REPLAY_DIR` (351c902, FG-S407-E).
  `/v1/replay/summary`, `/v1/replay/events`, `/v1/replay/verify`,
  `/v1/governance/interventions` and `/v1/governance/stats` resolve the
  log a caller names inside that directory, as `/v1/replay/diff`
  already did; before, they opened the path the caller passed. A name
  with a path separator, a leading dot, a NUL byte or more than 255
  characters is refused. `POST /v1/chat` with a `replay_mode` other
  than `off` needs a valid API key (401 without one); in record mode it
  writes only a `.jsonl` name inside the directory and never creates
  the directory. Before, the chat passed its `replay_log` to the event
  store, which in record mode created parent directories and appended.
- `POST /v1/run` needs a valid API key for any mode other than
  `dry-run` and for `consult_memory` and `apply_remedy` (36c21b0,
  844a872). A caller without a key keeps dry-run with the default flags
  and `emit_trace`.
- Every channel of `POST /v1/webhook/{channel}` runs the key check of
  the other routes (3ee4bae): a wrong key is answered 401, a request
  without a key is admitted as before. Before, the telegram channel
  skipped the check.
- `nous_api.py` loads its environment from the file named by
  `NOUS_ENV_FILE` when that variable is set, else from the shared
  `.env` as before (7b5b714). With `NOUS_ENV_FILE` set, start-up stops
  with SystemExit when python-dotenv is not importable or the file does
  not load, missing or empty (2c6d57a). Without the variable nothing
  changes.

### Added  <!-- __s405_changelog_expect_signer_v1__ -->

- `--expect-signer BASE64` on both offline conformance verifiers: the
  unanchored `verify_conformance_offline.py` that
  `nous conformance certify` emits, and the anchored one that
  offline_verifier_builder.py emits. With it, the certificate's
  embedded public key must equal the given raw 32-byte Ed25519 key, or
  the verifier prints "FAIL: certificate signer is not the expected
  key" and exits 1. A value that is not base64 of 32 bytes exits 2. The
  key is an argument the auditor supplies, never a constant in the
  emitted script, which ships with the evidence under review (fd840e6,
  FG-S415-X).
- `expected_signer_b64`, an optional request field on
  `/v1/verify-conformance` and on `/v1/verify-dossier` (V1 and V2).
  Absent or null, the response is unchanged. Equal to the embedded key,
  the response equals the default one. Another key: conformance verdict
  FAIL with signature detail "certificate signer is not the expected
  key"; dossier V2 REJECT and V1 signature_ok false, each with
  "manifest signer is not the expected key". A malformed key:
  conformance MALFORMED, dossier REJECT, with "expected signer key is
  not a base64 raw 32-byte Ed25519 public key".
- Library: `verify_certificate_signature(cert, *,
  expected_public_key_b64=None)` and `verify_certificate_from_json(...,
  *, expected_signer_b64=None)` in conformance.py.
- claim_lint 1.3.0: a `[signer]` predicate. On the paths listed in
  claims.toml `[signer]`, the terms "authentic", "authenticity",
  "authenticated", "author signature" and "verified identity" must name
  their scope in the same sentence.

  A pinned-signer pass evidences that the artifact was signed by the
  holder of the expected key; who holds that key is established out of
  band. Without the option or field, the embedded key is not checked
  against any expected signer. No signing, certificate, manifest or
  schema field changes. Docs: docs/RUNTIME_CONFORMANCE.md.

### Changed  <!-- __s405_changelog_d8_reread_v1__ -->

- `pricing/defaults.toml`: eight entries re-verified on 2026-10-26 against
  first-party pages fetched and hashed on the release host:
  `claude-opus-4-7`, `claude-sonnet-4-6`, `claude-haiku-4-5`,
  `deepseek-flash`, `gpt-5-2`, `gpt-5-mini`, `gpt-4o-mini` and
  `gemini-3-1-pro`. Every rate equals the page; `verified_date` and
  `notes` change, and each entry's notes name the page and its sha256.
  `deepseek-flash`'s `source_url` gains its trailing slash, the address
  that serves the pricing page. Under `--smt` these entries, except
  `gpt-5-mini` (next item), are refused from 2027-01-25 instead of from
  2026-12-28. The canonical pricing digest written into manifests moves
  from d5d51912 to b87b1836. Design: docs/ONE_PRICE_SOURCE_DESIGN.md
  section 26 (D405-1 to D405-6).
- `gpt-5-mini` carries `removed_after = "2026-12-11"`. OpenAI's
  deprecations page now lists the alias with the snapshot
  `gpt-5-mini-2025-08-07` for shutdown on that day. From 2026-12-12
  `--smt` refuses it ("removed on 2026-12-11"); its recommended
  replacement has no entry in the table (D405-4).
- `tests/test_s388_d8_reread.py`, which pinned the 2026-09-28 read, is
  replaced by `tests/test_s405_d8_reread.py` (D405-6).
- Wording only, machine fields unchanged: the offline verifiers' SCOPE
  line, the `/v1/verify-dossier` V2 human_readable texts for an
  ed25519_only ACCEPT or REJECT and for rekor_anchored,
  docs/RUNTIME_CONFORMANCE.md, and three blog sentences (two dated
  errata) no longer call a signature "authentic" or an "author
  signature"; they say it verifies under the key the artifact carries.
  A consumer that compared the human_readable text must change
  (fd840e6).
- When a world declares `events`, `verify_conformance` (the library and
  `nous conformance verify`) refuses, with ConformancePreconditionError,
  a trace tool_call whose action label is missing or not a declared
  event (37b8783, S414). Before, such a call passed: five calls
  labelled SearchDocs2 against at_most(3, SearchDocs) gave ok True.
  With no events declared, nothing changes.
- The SMT spec canonical form carries one `DE:<event>` line per
  declared event, so for a program that declares `events` the spec
  digest differs from the one 6.0.3 computes for the same source and
  pricing table (d5d51912: templates/sequence_law_demo.nous d54bd18c to
  69c3298e, templates/quorum_gated_demo.nous a5da9a14 to 53503c57,
  vsa_conformance_vector_v1.nous 4c9d53a4 to 587fd2f3; a program with
  no events is unchanged, examples/demos/cert-4679350 bb93270f). Online
  re-derivation (`nous conformance verify`, `nous dossier`) was
  already bound to the minting version, because the canonical form
  carries the NOUS version: re-derive a manifest with the version it
  records. The offline verifiers do not re-derive the spec (37b8783).
- Docs: README.md, docs/VERIFY_DOSSIER.md and website/verify.html named
  a `nous dossier verify` command the CLI does not have and a
  standalone download of `verify_offline.py` that is withdrawn
  (docs/adr/ADR-0009-standalone-verifier-withdrawal.md). They now give
  the `verify_offline.py` inside the dossier directory, and
  `nous dossier <source> --manifest <manifest> --prices <prices>` run
  with the NOUS version the manifest records, with
  `nous verify-cost cost.farkas.json --manifest manifest.json` for the
  cost-cap certificate.
- Server side, not in the package: the NOESIS modules read their
  data-file locations through `noesis_paths.data_dir()`. With
  `NOESIS_DATA_DIR` unset every path is as before; when set it must be
  an existing directory, or the process stops at start (d03ebdf).
  <!-- __s405_changelog_s423_s414_v1__ -->

### Fixed  <!-- __s405_changelog_ide_v1__ -->

- The web IDE's default program began with a `//` comment, which the
  grammar does not accept, so the shipped default failed to parse at
  1:1. It now begins with `#`, the grammar's only comment form, and the
  editor highlights `#` comments instead of `//` and `/* */` (5663627,
  FG-S406-A).

### Known limits  <!-- __s405_changelog_opus4_alias_v1__ -->

- `claude-opus-4` is still an alias of `claude-opus-4-7`, priced at 5 and
  25 USD per 1M input and output tokens, while Anthropic's pricing page
  lists Claude Opus 4 at 15 and 75 (D388-4, D405-5).
- website/replay.html and website/governance.html still ask for a "Log
  path" and show absolute paths as placeholders; the routes now take a
  name inside `NOUS_REPLAY_DIR` and refuse a path (351c902).
- `nous verify-cost --manifest` compares the certificate's sha256 with
  the manifest's `cost_farkas_sha256` and does not check the manifest
  signature; its help and output still say "the signed manifest", and
  it exits 0 with one signature bit flipped. The signature is checked
  by `verify_offline.py` and by `nous dossier`.

### Notes  <!-- __s405_changelog_why_major_v1__ -->

- 7.0.0 is a major version because it refuses or removes behaviour
  6.0.3 accepted: the telegram channel of the webhook, `callback_url`,
  a paid tier reached from the chat routes, `/v1/run` modes other than
  dry-run without a key, and chat replay without a key; and
  `verify_conformance` refuses traces with an undeclared action label
  that passed before (37b8783).


## [6.0.3]  <!-- __s402_changelog_v6_0_3__ -->

### Added  <!-- __s402_changelog_declared_cost_v1__ -->

- When the cost cap is PROVEN, `nous verify --smt` prints the declared
  total and the headroom, read from the cost-cap Farkas certificate the
  same run writes (`cost.farkas.json`), and one line per soul, after
  the "bounded by" line. For the AML example:

      declared total_cost = 0.0015 USD (3/2000) = cost_cap 1/2 - certificate residual 997/2000
      headroom = 0.4985 USD (997/2000), the certificate residual
        Screener: 500 in x 1.00/M + 200 out x 5.00/M = 3/2000 per tick x 1 ticks

  The headroom is the certificate's residual; the declared total is the
  certificate's cost_cap minus that residual. No figure is recomputed
  from tokens and prices. Before anything is printed the certificate
  passes four checks in order: check_serialized, variable cancellation,
  check_serialized_cost, and byte equality with the certificate
  re-derived from the spec. When one fails, or no certificate exists, a
  note on stderr names the cause and the verdict block prints as
  before. The verdict, the exit code, the manifest and cost.farkas.json
  do not change. The declared total describes the envelope the program
  declares, priced at the governed table; it is not a measured cost of
  a run. Design: docs/COST_BOUND_DISPLAY_DESIGN.md (D400, D401, section
  13); guide: docs/COST_VERIFICATION_GUIDE.md.

### Changed  <!-- __s402_changelog_vr003_v1__ -->

- The VR003 message of the verifier, as served by `/v1/verify`, keeps
  its text and appends the same two figures, for the AML example
  "Declared total_cost 0.0015 USD (3/2000) = cost_cap 1/2 minus the
  Farkas certificate residual 997/2000 (the headroom); basis: declared
  tokens x table price x max_ticks.", or the refusal cause. Severity
  and tier do not change. A consumer that compared the whole message
  must change.

## [6.0.2]  <!-- __s389_changelog_v6_0_2__ -->

### Fixed  <!-- __s387_changelog_anchor_journal_v1__ -->

- `mint_release_vsa.py anchor`, rerun after a failure that follows the
  Rekor POST, resumes instead of submitting a second Rekor entry. It keeps
  an attempt journal beside the bundle directory,
  `<dir>.anchor-journal.json`, written before the POST and updated with
  the entry after it. A rerun after a TSA, bundle-write, self-verify or
  index-write failure resumes from the journal without a POST. A rerun
  after a POST whose outcome is unknown (a timeout or an HTTP error after
  the request left the host) refuses, because an entry may exist. A POST
  that could not connect removes the journal, and a rerun starts fresh.
  A journal deleted by hand re-enables a second submission. Network and
  write failures end in `ANCHOR REFUSED` with rc 2 instead of a
  traceback. The journal is local operator state, not evidence; the
  bundle, the index and the offline verifier are unchanged. Design:
  docs/ANCHOR_JOURNAL_DESIGN.md.

### Changed  <!-- __s387_changelog_cycle_summary_v1__ -->

- The runtime's heartbeat summary log line no longer prints
  `cost=$0.000000/<ceiling>`. Nothing in the runtime meters spend, so the
  figure was always zero, also in processes where DreamEngine or
  immune_engine call a model. The line now reads
  `Cycle N summary: spend=not-metered pre_check_ceiling=$<ceiling>
  sense_cache=<hits>hit/<misses>miss`. A log reader that parsed the old
  `cost=` field must change. Design: docs/ONE_PRICE_SOURCE_DESIGN.md
  section 24 (D387-1).
- `pricing/defaults.toml`: eight entries re-verified on 2026-09-28 against
  first-party pages fetched and hashed on the release host:
  `claude-opus-4-7`, `claude-sonnet-4-6`, `claude-haiku-4-5`,
  `deepseek-flash`, `gpt-5-2`, `gpt-5-mini`, `gpt-4o-mini` and
  `gemini-3-1-pro`. Every rate equals the page; only `verified_date` and
  `notes` change, and each entry's notes name the page and its sha256.
  Under `--smt` these entries are refused from 2026-12-28 instead of from
  2026-12-08 (the three Anthropic entries), 2026-12-16 (`deepseek-flash`)
  and 2026-12-17 (the other four). The Anthropic notes also name what the
  `--smt` bound does not cover: cache writes and, for the 4.6 and later
  models, US-only inference. The canonical pricing digest written into
  manifests moves from 1f0a3ede to d5d51912. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md section 25 (D388-1 to D388-5).
  <!-- __s388_changelog_d8_reread_v1__ -->

### Known limits  <!-- __s388_changelog_opus4_alias_v1__ -->

- `claude-opus-4` is an alias of `claude-opus-4-7` and is priced at its
  rates, 5 and 25 USD per 1M input and output tokens. Anthropic's pricing
  page lists Claude Opus 4 at 15 and 75, and its deprecations page gives
  `claude-opus-4-20250514` as retired on 2026-06-15. Re-dating
  `claude-opus-4-7` re-dates the alias. What the name should mean is a
  later decision (docs/ONE_PRICE_SOURCE_DESIGN.md section 25, D388-4).


## [6.0.1]  <!-- __s382_changelog_v6_0_1__ -->

### Fixed  <!-- __s381_changelog_parse_error_v1__ -->

- A parse error gives the same text in every process. The lines after
  "Expected one of:" followed the per-process string hash seed, so the
  same source could give a different message from one run to the next
  (8 orders over 8 seeds for one tracked program). `parse_nous` now
  lists them sorted by terminal name, the order lark's master branch
  uses and no lark release carries yet. The fix reaches the 422
  `detail.error` of `/v1/compile`, `/v1/verify`, `/v1/run`, `/v1/chat`
  and `/v1/chat/stream`, the CLI `Parse error:` line, the REPL and the
  diagnostics of `lsp_server.py`. Only the order of those lines
  changes. The raised exception keeps lark's class and attributes
  (`expected`, `accepts` and `allowed` stay lark's sets), and the lark
  floor is unchanged. Design: docs/PARSE_ERROR_DETERMINISM.md.


## [6.0.0]  <!-- __s378_changelog_v6_0_0__ -->

### Changed

- The continuity offline verifier (`nous continuity emit-verifier`,
  `verify_continuity_offline.py`, and `nous continuity verify` with
  `--log-key` or `--prior-checkpoint`, which runs it) prints `EVIDENCES:`
  instead of `PROVES:` for the segment in-envelope (S185), cap-value
  monotonicity (S186) and policy-digest constancy (S187) legs, and its
  `NOTE` lines say "does not hold" instead of "NOT proven". These checks
  are boolean and exact-rational comparisons over root-committed
  certificate fields, not Z3 or Farkas results
  (docs/RESERVED_VERB_AUDIT_DESIGN.md, D376-3). The Farkas
  `PROVES-budget` line is unchanged.
- Breaking for `--json` consumers of that verifier: the key `proven` in
  `segment_inenvelope`, `segment_cap_monotonic` and
  `segment_policy_monotonic` is renamed `holds`, and every `--json`
  object it prints carries `report_schema_version: 2`. Values, verdicts
  and exit codes are unchanged. A verifier emitted by 5.85.1 or earlier
  keeps the old form until it is re-emitted. Key map:
  docs/CONTINUITY_LEDGER.md.
- CLI help, printed boundary lines and docstrings that applied the
  reserved verb to signatures, digests, log inclusion or trace checks now
  name the method: the `nous conformance` help, the `--annex-iv-map`
  help of `nous dossier`, the boundary line of the emitted
  `verify_annex_iv_map.py`, the scope text of the emitted
  `verify_conformance_offline.py`, and module docstrings.
<!-- __s377_changelog_patch_b_v1__ -->
- Breaking for clients of `POST /v1/verify`: the 200 body now starts with
  `"schema_version": 2`. `proven` holds only the passing items whose tier
  is `PROVEN` (today VR003, the cost-cap check by Z3); every other passing
  item, of tier `VERIFIED`, `ESTIMATED`, `REPORTED` or none, is in the new
  key `evidenced`, which follows `proven`. Items in both lists carry
  severity `PASS`; their code, category, message and tier are unchanged.
  Until now `proven` held every passing item with severity `PROVEN`,
  whatever its tier. The body of a program that fails validation carries
  `"proven": []` and `"evidenced": []`. An item whose severity the route
  does not know is refused with 422 `VERIFY001` instead of being passed
  through. Error bodies, `nous verify` and the Python
  `VerificationResult` are unchanged (docs/RESERVED_VERB_AUDIT_DESIGN.md,
  D378-1 to D378-10).
- The web IDE reads both body shapes, no longer counts an item without a
  tier as `PROVEN`, and lists such an item as UNTIERED.
<!-- __s378_changelog_verify_v2_v1__ -->

### Notes

- 6.0.0 is a major version because two machine-read outputs change
  shape: the `/v1/verify` 200 body (`schema_version` 2) and the
  continuity verifier's `--json` output (`report_schema_version` 2).
  A client that reads either output should check that field and refuse
  a value it does not know.


## [5.85.1]  <!-- __s369_changelog_v5_85_1__ -->

### Changed

- `nous dossier` reports a pricing refusal that arises after the
  manifest was signed as a dossier build failure. When the model has
  been removed, or its price has passed 90 days under `--smt`, since
  the signing, `build_dossier` raises `DossierError` "SMT emit failed
  (UnpriceableSmtModel): soul '<name>': <cause>" with the
  `UnpriceableSmtModel` as its `__cause__`, and `nous dossier` prints
  "ERROR: dossier build failed: ..." and exits 1. Through 5.85.0 it
  printed "ERROR: unexpected failure: UnpriceableSmtModel: ..." and
  exited 3. What is refused does not change, and a dossier that builds
  is byte-identical. Design: docs/ONE_PRICE_SOURCE_DESIGN.md section 22.

### Notes

- 5.85.0's first known limit no longer holds.
- From 2026-09-28 a manifest that names `deepseek-r1` and was signed on
  or before 2026-09-27 no longer builds a dossier; `nous dossier` gives
  the refusal above.
- Measured against 5.85.0 (docs/ONE_PRICE_SOURCE_DESIGN.md section
  21): the commands that catch these refusals broadly report them as
  the 5.85.0 entry says, and every command that emits SMT refuses
  `deepseek-r1` from 2026-09-28 with the typed message.

### Known limits  <!-- __s369_changelog_known_limits_v1__ -->

- Compiled trace and `run_shas` let a pricing table that does not load
  through as a raw error (as in 5.85.0).
- `nous dossier` judges `--smt` freshness at the build date, not at the
  date the manifest was signed (design section 22, D4).


## [5.85.0]  <!-- __s367_changelog_v5_85_0__ -->

### Changed

- A soul model that `emit_smt` cannot price is a typed refusal. A model
  the pricing table does not carry, a removed model, a per-hour model
  and a model whose price is more than 90 days old under `--smt` raise
  `UnpriceableSmtModel`, a subclass of `EmitError` and so of
  `ValueError`, with the message "soul '<name>': <cause>" and the
  pricing error as its `__cause__`. `get_price_for_smt` itself keeps its
  `KeyError` and `ValueError`. `nous verify --smt` and `nous emit-smt`
  print "ERROR: cannot emit SMT for <file>:" and the cause and exit 3;
  `nous governance ledger --source` prints "REFUSED: --source emit
  failed: <cause>" and exits 1. Before, all three printed a raw
  `KeyError` or `ValueError` traceback and exited 1. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md section 20.
- Compiled trace (`compiled_trace.run_compiled_with_trace`) raises
  `CompiledTraceError` "cannot derive the trace subject binding:
  <cause>" for such a model and "parse failed: <cause>" for a source
  that does not parse, each with the original error as its `__cause__`.
  Its docstring now lists exactly what raises `CompiledTraceError`.
- Commands that already caught these errors keep their exit codes and
  now print the typed name and an unquoted message: `nous conformance
  certify` and `verify` (exit 2), `nous dossier-spec` (exit 1), `nous
  run --emit-trace` (exit 1), `POST /v1/run` and `POST /v1/skill/export`
  (422). `nous verify` without `--smt` and `POST /v1/verify` are
  unchanged: VR003 stays silent for such a model and VR001 names the
  cause.
- `deepseek-r1`'s pricing entry is unchanged. From 2026-09-28 its price
  is more than 90 days old, and `nous verify --smt` refuses it with the
  typed message and exit 3.

### Notes

- docs/COST_VERIFICATION_GUIDE.md says a model not in the pricing table
  makes `--smt` "fail with a clear error". Through 5.84.0 it failed with
  a traceback; from 5.85.0 the statement holds.
- Correction to 5.84.0: its known limit gave compiled trace's raw
  `ValueError` for a removed or per-hour model only. The same raw
  `ValueError` reached `nous verify --smt`, `nous emit-smt` and the
  governance ledger, a model more than 90 days old raised it as well,
  and compiled trace raised a raw parse error for a source that does
  not parse.

### Known limits  <!-- __s367_changelog_known_limits_v1__ -->

- `nous dossier` reports this refusal as "ERROR: unexpected failure",
  exit 3. It is reachable only when a model is removed or ages past 90
  days after its manifest was signed.
- Compiled trace and `run_shas` let a pricing table that does not load
  through as a raw error.
- Unchanged since 5.84.0, since this release changes only smt_emit.py and
  compiled_trace.py: `nous run` without `--hot` checks no soul model
  against the pricing table; a compiled program run directly prints a
  raw `UnpriceableSoulModel` traceback; `nous dossier --prices` with a
  path that exists but does not load, or whose table does not match the
  manifest, still falls back to a layer that matches; a clone spawned by
  mitosis carries no model, so its cost check prices by tier; the dream
  and immune engines still dispatch `deepseek-v4-flash` and
  `mistral-small-latest`, and `mistral-small-latest` has no pricing
  entry.

## [5.84.0]  <!-- __s366_changelog_v5_84_0__ -->

### Changed

- An explicit pricing path that is not a regular file is an error.
  `load_pricing` raises `PricingPathError`, a `FileNotFoundError` whose
  message starts with the cause and names the path, before any other
  pricing layer is consulted. `nous verify --smt` exits 3, `nous
  emit-smt` 2, `nous prices verify` and `nous prices age` 2, `nous
  dossier-spec` 1 and `nous governance ledger --source` 1, each with the
  loader's message. `nous prices show` marks no layer active and exits 2.
  `nous dossier` refuses before it searches the other layers, exit 1. A
  directory given as `--prices` is refused the same way. Without
  `--prices` the layered lookup is unchanged. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md section 18.
- A soul model the pricing table cannot price is reported as a build
  error. `nous run --hot` prints "Error: cannot build the runtime:
  <cause>" and exits 1 instead of a traceback. `nous replay --mutate`
  prints "error: cannot build the runtime for <source>: <cause>" and
  exits 1 instead of reporting a divergence with exit 4. Design: section
  19.
- Hot reload builds the new runtime before it removes, swaps or adds any
  soul. A refused build leaves the running world unchanged, is logged as
  a refused swap and is not counted as a reload. Before, souls the edit
  removed stayed removed and souls it added were never added.
- Hot reload carries a soul's declared model along with its tier. Before,
  an edit that changed a soul's model left the runtime's cost check
  pricing the model the world started with.

### Notes

- Correction to 5.82.0: its known limit on a missing `--prices` path
  named conformance, which always refused one, and did not name `nous
  dossier-spec`, which fell back.
- Correction to 5.83.0: its known limit on `UnpriceableSoulModel` was
  wrong for three of the four commands it named. `nous run` without
  `--hot` never builds the generated runtime, so it never meets the
  refusal; `nous replay --mutate` reported it as a divergence; compiled
  trace fails earlier, as the second known limit below says. Only `nous
  run --hot` and a compiled program run directly printed the traceback.

### Known limits  <!-- __s366_changelog_known_limits_v1__ -->

- `nous run` without `--hot` checks no soul model against the pricing
  table: the refusal covers the generated runtime only.
- `nous verify --smt`, `nous emit-smt`, the governance ledger and compiled
  trace report a model the table does not carry as a raw `KeyError`
  traceback; compiled trace raises a raw `ValueError` for a removed or
  per-hour model.
- A compiled program run directly (`python prog.py`) still prints a raw
  `UnpriceableSoulModel` traceback.
- `nous dossier --prices` with a path that exists but does not load, or
  whose table does not match the manifest, still falls back to a layer
  that matches.
- A clone spawned by mitosis carries no model, so its cost check prices by
  tier.
- The dream and immune engines still dispatch `deepseek-v4-flash` and
  `mistral-small-latest`; `mistral-small-latest` has no pricing entry.

## [5.83.0]  <!-- __s365_changelog_v5_83_0__ -->

### Changed

- A generated program passes each soul's declared model to the runtime:
  every `SoulRunner(...)` call gains a `model="..."` argument, so
  regenerating a program changes its Python. The runtime's cost check,
  run before each message-driven cycle, prices its fixed estimate (500
  input and 200 output tokens) by that model through the pricing table
  instead of by the tier label. A soul that runs on the heartbeat is not
  checked, as before. The runtime still does not meter observed spend.
  The shipped `templates/trading_floor.py` is regenerated. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md section 17.
- `build_runtime()` in a generated program refuses a soul whose declared
  model the pricing table cannot price: not in the table, removed, or
  billed per hour. It raises `UnpriceableSoulModel`, whose message starts
  with the reason and names the model. The same program already fails
  `nous verify` with a VR001 error since 5.82.0.
- The mitosis runtime re-verify names each soul's declared model instead
  of `runtime` and `cloned`. It still passes no pricing table, so clone
  admission is still estimated by tier.

### Known limits  <!-- __s365_changelog_known_limits_v1__ -->

- `nous run`, replay, hot reload and compiled trace report the refusal as
  an uncaught `UnpriceableSoulModel` traceback, not a one-line message.
- A clone spawned by mitosis carries no model, so its cost check prices by
  tier.
- The dream and immune engines still dispatch `deepseek-v4-flash` and
  `mistral-small-latest`; `mistral-small-latest` has no pricing entry.

## [5.82.0]  <!-- __s364_changelog_v5_82_0__ -->

### Fixed

- `/v1/verify` labelled every error, warning and info finding with tier
  `PROVEN`, including the VR001 cost estimate and notes about checks that
  did not run. `PROVEN` now appears only on the Z3/Farkas cost bound
  (VR003) when it holds. An error or warning carries the tier of the
  check that raised it when that check has one (VR001 and VR002 are
  `ESTIMATED`); an info note, a finding from a check that never passes
  affirmatively, and a VR003 error carry `null`. The CLI report prints no
  tiers and does not change. Design: docs/ONE_PRICE_SOURCE_DESIGN.md
  sections 16.2 and 16.6. <!-- __s364_changelog_f1_v1__ -->
- The immune engine's default LLM caller no longer tries
  `claude-3-haiku-20240307`, which Anthropic retired on 2026-04-20. That
  leg could not return text: the caller logged a warning and returned an
  empty string. DeepSeek (`deepseek-v4-flash`) and Mistral
  (`mistral-small-latest`) remain, as listed in the 5.81.0 known limits.
  Design: docs/ONE_PRICE_SOURCE_DESIGN.md section 16.3.
  <!-- __s364_changelog_e5_v1__ -->

### Changed

- `nous verify` and `/v1/verify` return the same findings for the same
  program. The CLI loads the pricing table (the layered lookup, or
  `--prices`, which now applies to plain `nous verify` as well as
  `--smt`) and passes it to the verifier, so the Z3/Farkas cost bound
  (VR003) runs from the CLI as it did from the API. On an install
  without the `smt` extra, a program that declares `cost_cap` now fails
  `nous verify` with a VR003 error naming `pip install nous-lang[smt]`,
  as `/v1/verify` does on such a host. This covers the nine
  CLI commands that run the verifier: `verify`, `dream`, `immune`,
  `mitosis`, `consciousness`, `metabolism`, `symbiosis`, `telemetry` and
  `retire`.
- With a pricing table, VR001 and VR002 price each soul by its declared
  model through the table instead of by tier label, with the `--smt`
  per-call formula over the verifier's token estimates. A model the
  table does not hold, holds as removed, bills per hour, or prices in a
  currency other than the cost law's is a VR001 error; there is no Tier1
  fallback. A price older than 30 days, or a deprecated entry, is a
  VR001 warning. Programs that declare a model absent from the table now
  fail `nous verify` and `/v1/verify`: 27 of the 88 souls in the
  repository's parseable .nous files do, none in the shipped templates.
  Without a table (the runtime mitosis gate) the verifier keeps the
  tier-label estimate.
- A pricing table that fails to load is an error on both surfaces
  (`Error: pricing table could not be loaded` from the CLI, a 422 from
  the API); the API used to skip VR003 without a finding. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md sections 16.4 and 16.7.
  <!-- __s364_changelog_p2_v1__ -->

### Added

- `tests/test_s364_nonaffirmative_tiers.py` fails if a non-affirmative
  finding carries `PROVEN`, if an info note carries a tier, or if the
  verifier's tier map drifts from the tiers its checks carry when they
  pass. <!-- __s364_changelog_f1_test_v1__ -->
- `tests/test_s364_immune_providers.py` fails if the immune engine's
  default caller calls Anthropic, or lists a model the pricing table
  cannot price or marks removed, other than the disclosed
  `mistral-small-latest`. <!-- __s364_changelog_e5_test_v1__ -->
- `tests/test_s364_one_verify.py` fails if `nous verify` and `/v1/verify`
  return different finding sets for a shipped template or fixture, if a
  CLI command runs the verifier without a table, if VR001 prices by tier
  where a table is supplied, or if a pricing load failure passes without
  an error. `tests/test_s189_vr003_unpriceable.py` now expects a VR001
  error for an unpriceable model; VR003 stays dark for it.
  <!-- __s364_changelog_p2_test_v1__ -->

### Known limits  <!-- __s364_changelog_known_limits_v1__ -->

- The mitosis (VMI) and dream (VDR) estimates still price by tier label:
  a clone names only a tier and a dream mind is optional. The runtime
  mitosis gate re-runs the verifier without a table.
- VR001 still estimates tokens (300 plus 500 per sense in, 200 out); it
  does not read a soul's declared tokens.
- The tier-label cost constants in the verifier, runtime, profiler, cost
  oracle and behavioral diff carry no verification date.
- `deepseek-r1` refuses under `--smt` from 2026-09-28, deliberately, and
  is past the 30-day VR001 warning.
- `dream_engine`, `immune_engine` and the code generated for a
  `dream_system` without a dream mind still dispatch `deepseek-v4-flash`;
  `mistral-small-latest` in both engines has no pricing entry.
- Every `pricing_model = "free"` entry counts as current, so free
  entries start no staleness clock.
- `--prices` naming a missing file still falls back to the next pricing
  layer without an error under `--smt`, `nous emit-smt`, `nous prices`,
  conformance, the dossier and the governance ledger; plain
  `nous verify` and its eight sibling commands refuse it.
- A `/v1` chat replay log recorded on the 5.80.2 cascade may not replay
  on this one. Not measured.


## [5.81.0]  <!-- __s363_changelog_v5_81_0__ -->

### Fixed

- Shipped copy stated the Z3 cost bound as a limit on what an agent
  spends. The bound is proven over the declared cost envelope (each
  soul's declared tokens at the pinned prices, over `max_ticks`);
  nothing meters or caps what a run spends, and LLM calls made by the
  dream and immune engines are not in the bound. README, the cost
  verification guide, the Annex IV mapping, the homepage, the coverage
  page, the docs page and the blog now say so. The homepage and the
  coverage page no longer say NOUS proves the cost ceiling: the bound
  reads the world `cost_cap`, never the per-cycle cost law. The mitosis
  gate and the resource category are static checks whose cost part is
  an estimate from tier constants, no longer called formally verified.
  docs/SKILL_EXPORT.md no longer says the cost law and `cost_cap:` are
  equivalent at runtime; the generated runtime reads only the law.
  Findings: docs/ONE_PRICE_SOURCE_DESIGN.md section 14.
  <!-- __s362_changelog_claims_v1__ -->

### Changed

- `nous_runtime.RUNTIME_TIERS`, the cascade behind `/v1` chat, chat
  stream, webhook, the soul router and `nous run --mode live`, takes each
  tier's price from the pricing table instead of literals in the module.
  A tier whose model the table cannot price, or whose entry is removed or
  billed per hour, refuses before any network call and the cascade moves
  on; "free" is the entry's `pricing_model`. The cascade keeps three
  tiers: `nvidia/nemotron-3-super-120b-a12b:free` and
  `google/gemma-4-31b-it:free`, new free entries each backed by
  OpenRouter's single-model endpoint read and hashed on Server A on
  2026-09-19, and DeepSeek, now dispatched as `deepseek-flash`, the name
  DeepSeek's pages say to use. Removed: three OpenRouter ids that are no
  longer in the catalog and `claude-3-haiku-20240307`, retired
  2026-04-20; each already failed at dispatch. The DeepSeek tier's
  reported call cost moves from 0.14/0.28 to 0.30/1.20 per 1M, the
  table's Flash entry (the peak band). The canonical pricing digest
  written into manifests moves from 686d1cf2 to 1f0a3ede. Restart
  nous-api after upgrading: it caches the table. This closes the 5.80.2
  known limit on `RUNTIME_TIERS`. Design:
  docs/ONE_PRICE_SOURCE_DESIGN.md section 15.
  <!-- __s363_changelog_p1_v1__ -->

### Added

- `tests/test_s362_claims_copy.py` fails if a corrected claim returns,
  or if codegen starts reading `cost_cap`, smt_emit starts reading the
  cost law, or VR001 stops pricing from tier constants; each would make
  the new copy stale.
- `tests/test_s363_runtime_tiers_pricing.py` fails if a cascade id stops
  resolving in the shipped table, resolves through an alias, carries a
  removal date or hourly billing, or if a tier's cost fields or free
  status differ from the table's, and checks that a refused tier never
  builds a network client. <!-- __s363_changelog_p1_test_v1__ -->

### Known limits  <!-- __s363_changelog_known_limits_v1__ -->

- `deepseek-r1` refuses under `--smt` from 2026-09-28, deliberately, as
  in 5.80.1.
- `dream_engine`, `immune_engine` and the code generated for a
  `dream_system` without a dream mind still dispatch `deepseek-v4-flash`.
  DeepSeek says that name is temporarily routed to V4.1 Flash and gives
  no end date. The engines' `mistral-small-latest` has no pricing entry.
- Every `pricing_model = "free"` entry counts as current in
  `nous prices age` and under `--smt`, so the `verified_date` of the two
  OpenRouter free entries starts no clock.
- A `/v1` chat replay log recorded on the 5.80.2 cascade may not replay
  on this one: the replay key includes the tier name and the model. Not
  measured.
- `nous verify` from the CLI runs the tier-label estimate (VR001) without
  the Z3 bound over pricing (VR003); the API runs both, as in 5.80.2.
- The tier-label cost constants in the verifier, runtime, profiler, cost
  oracle and behavioral diff carry no verification date, as in 5.80.2.


## [5.80.2]  <!-- __s361_changelog_v5_80_2__ -->

### Fixed

- `deepseek-v4-flash` is now an alias of `deepseek-flash` in
  `pricing/defaults.toml`. DeepSeek still accepts the legacy name, has
  retired the model, and bills its requests at the Flash price; the
  entry's notes name both first-party pages and their sha256. A `--smt`
  bound over the legacy name now uses the Flash rates (0.30/1.20 per 1M,
  the peak band) instead of 0.14/0.28, which was below both published
  bands, and it follows the `deepseek-flash` freshness clock instead of
  refusing as stale from 2026-10-06. No `verified_date` moved. The
  canonical pricing digest written into manifests moves from 32400dc5 to
  686d1cf2. This closes the second 5.80.1 known limit.
  <!-- __s361_changelog_v4flash_alias_v1__ -->
- The documentation page no longer says the generated runtime's circuit
  breaker trips when spend exceeds `cost_ceiling`. No shipped module calls
  `CostTracker.charge`, so observed spend is never metered; the runtime's
  only cost check compares a fixed per-call estimate at the tier price
  with the ceiling. The 5.80.1 notes called `runtime.CostTracker` a spend
  limit; it is not one.
  <!-- __s361_changelog_runtime_copy_v1__ -->

### Added

- `tests/test_s361_v4flash_alias.py` asserts against the shipped table:
  the legacy name resolves to `deepseek-flash`, carries no price, date or
  lifecycle of its own, prices at the target past 2026-10-06, refuses on
  the target's clock, and carries its evidence into the canonical digest.
- `tests/test_s361_runtime_copy.py` fails if the documentation page
  claims a spend breaker, or if a shipped module starts calling
  `CostTracker.charge` while the page says spend is not metered.
- `docs/ONE_PRICE_SOURCE_DESIGN.md`: design for routing every dollar
  figure through `pricing.py`. Design only; nothing built.

### Known limits

- `deepseek-r1` refuses under `--smt` from 2026-09-28, deliberately, as
  in 5.80.1.
- `nous_runtime.RUNTIME_TIERS` still dispatches the id
  `deepseek-v4-flash` and computes call cost at 0.14/0.28 per 1M, while
  the pricing table resolves the same name to 0.30/1.20.
- `nous verify` from the CLI runs the tier-label estimate (VR001) without
  the Z3 bound over pricing (VR003); the API runs both, so the two can
  report different findings for the same program. VR001 is an
  error-level finding priced from tier constants that carry no
  verification date.
- The tier-label cost constants in the verifier, runtime, profiler, cost
  oracle and behavioral diff carry no verification date, as in 5.80.1.


## [5.80.1]  <!-- __s360_changelog_v5_80_1__ -->

### Fixed

- Pricing staleness is a claim about a vendor price. An entry with
  `pricing_model = "free"` can no longer go stale, and a `per_hour` entry
  is refused under `--smt` for its billing model before its date is read,
  so neither is refused from 2026-09-28 with an instruction to refresh a
  verification that no vendor publishes. `nous prices verify` now grades
  freshness the way `--smt` does, and `nous prices age` reports a
  `per_hour` row as not SMT-verifiable at any age instead of as stale.
  <!-- __s359_changelog_staleness_category_v1__ -->
- `pricing/defaults.toml`: four entries re-verified on 2026-09-17 against
  first-party pages fetched and hashed on the release host; each entry's
  notes name the page and its sha256. `gpt-5-2` cached input moves from
  0.875 to 0.175 and `gpt-5-mini` from 0.125 to 0.025, both previously
  five times the published rate. Both drop `input_cache_write_per_1m`,
  which OpenAI publishes as "-", and `gemini-3-1-pro` drops its
  unpublished cache-write rate. `gpt-4o-mini` gains its first
  `verified_date`; an entry with no date could never be refused as stale.
  Cached and cache-write rates do not enter a `--smt` bound, which prices
  uncached input and output, so no bound value moves. The canonical
  pricing digest written into manifests moves from 73199b82 to 32400dc5.
  <!-- __s360_changelog_pricing_reverify_v1__ -->
- `deepseek-chat` carries `removed_after = "2026-07-24"` and
  `renamed_to = "deepseek-flash"`, both from DeepSeek's own change log and
  API documentation. `--smt` refuses it as removed and names the
  successor, instead of pricing a model name the provider no longer
  accepts. `nous prices age` reports a removed entry the same way instead
  of grading it on its date.
  <!-- __s360_changelog_lifecycle_v1__ -->

### Added

- `tests/test_s360_shipped_table.py` asserts against the shipped pricing
  table, not a fixture: every `renamed_to` resolves, the re-verified
  entries clear the 2026-09-28 staleness date, and cache fields carry only
  published rates. Every earlier pricing test built its own TOML, so the
  shipped data had no gate.
- `tests/test_s359_staleness_category.py`,
  `tests/test_s359_verify_age_agreement.py` and
  `tests/test_s360_age_lifecycle.py` pin the behaviour above, each red
  before its change.

### Known limits

- `deepseek-r1` refuses under `--smt` from 2026-09-28, deliberately. It is
  an open-weights model served by many providers at widely different
  prices, and the table keys a price on model identity alone, so it cannot
  carry a bound that a single verification supports.
- `deepseek-v4-flash` keeps its legacy 0.14/0.28 entry. DeepSeek bills
  requests under that name at the Flash price, which the `deepseek-flash`
  entry records as 0.30/1.20, so a `--smt` bound taken over the legacy
  name understates. It refuses as stale from 2026-10-06; declare
  `deepseek-flash` instead.
- The runtime spend limits (`runtime.CostTracker`,
  `nous_runtime.BudgetGuard`) and the cost estimators price calls from
  constants keyed by tier label, not from `pricing/defaults.toml`, and
  those constants carry no verification date. They do not enter a `--smt`
  bound, and traces record tokens, not these costs.


## [5.80.0]  <!-- __s358_changelog_v5_80_0__ -->

### Changed

- Shipped templates no longer declare retired provider model ids.
  `claude-3-haiku`, which the provider retired on 2026-04-20 and which has
  no entry in `pricing/defaults.toml`, becomes `claude-haiku-4-5` at 6
  sites. `deepseek-v4-flash` becomes `deepseek-flash` at 13 sites: the
  provider documents the former as retired and serves its requests from
  V4.1-Flash at the Flash rate, so the legacy table entry at 0.14/0.28
  understated every `--smt` cost bound taken over it against a live
  0.30/1.20 peak. A bound must use the maximum, so the understatement was
  the one error class this project's use of "proves" cannot absorb.
  <!-- __s358_changelog_model_ids_v1__ -->
- The rename is verdict-neutral, measured before and after on every
  affected template: the four that emit SMT return PROVEN unchanged, and
  the other seven refuse on missing `cost_cap:` or `max_ticks:`
  declarations exactly as before.

### Added

- `tests/test_s358_shipped_template_pricing.py` binds every model declared
  by a shipped template to the pricing table. Nothing previously connected
  a `mind:` declaration to a pricing key at any gate, which is why the
  suite stayed green while `nous dossier-spec` refused over a documented
  workflow. The gate covers both grammar declaration sites (`mind_decl`
  and `dream_mind`) and is time-independent by construction: resolution is
  asserted with no date, lifecycle against a pinned one, and staleness not
  at all, so a release cannot break on a calendar date for a reason
  unrelated to the defect being gated.
  <!-- __s358_changelog_corpus_gate_v1__ -->
- `tests/test_s358_skill_chain_e2e.py` characterises the documented
  `skill-export` -> `dossier-spec` path end to end. It also pins two
  preconditions that are easy to lose: the skill directory name must equal
  the SKILL.md name, and `skill-export` refuses a world with no cost law.

### Fixed

- `tests/regression_baseline.json` registers `greek_tax_advisor.nous`,
  tracked since e3e74d6 but never baselined. The harness reports an
  unregistered file without failing, so the gap was silent.


## [5.78.0]  <!-- __s259_changelog_v5_78_0__ -->

### Changed

- The Producer now implements the SPEC section 9 checkpoint cadence.
  Previously a run emitted a single checkpoint at `run_end`; a checkpoint is
  now emitted whenever the uncovered-event threshold is reached
  (`checkpoint_every_events`, default 64, accepted range 1..256), whenever
  the time deadline elapses, and at `run_end`. The shape of an emitted trace
  therefore changes: a consumer that assumed one checkpoint per run will see
  many. `checkpoint_every_events` is a new `TraceBridge` constructor
  parameter, validated at construction. Wire `spec_version` is unchanged at
  `0.2.0`; `trace/SPEC.md` is revision 0.2.6-draft.
  <!-- __s259_changelog_cadence_v1__ -->
- Under the `rfc3161` and `both` anchoring backends the checkpoint rate is
  the TSA call rate, because the RFC 3161 request is a synchronous blocking
  POST inline in the emit path. Measured before release from Server A
  against `timestamp.sigstore.dev`: 100 sequential calls, 100/100 ok, 0 HTTP
  429, 0 network failures, mean 182 ms, p95 205 ms, max 237 ms. That
  EVIDENCES that no throttling was observed in 100 calls from one egress on
  one date; it is not a claim that no rate limit exists, and Sigstore
  publishes an availability SLO rather than a latency or rate-limit
  guarantee. On TSA failure SPEC 10.2 still applies: the checkpoint is
  emitted unanchored, the run continues, and the gap is reported.
  <!-- __s259_changelog_tsa_v1__ -->

### Fixed

- The SPEC normative hash no longer covers informative lines, so editorial
  changes to non-normative prose stop invalidating the baseline; RECOMMENDED
  is declared alongside the other RFC 2119 keywords; and the conformance
  vector set records its own scope, including the section 16 obligations no
  vector currently exercises. `trace/RESULTS.md` was corrected where it used
  a reserved word for a result that is evidenced rather than proven.
  <!-- __s259_changelog_spec_v1__ -->

### Notes

- The verifier-digest registry was minted for 5.78.0 and anchored to
  `log2025-1.rekor.sigstore.dev` at log index 39034230 (42 entries, signing
  key continuous with every prior release). All seven added digests are
  byte-identical to the 5.77.0 entries: the verifier templates did not
  change in this release, so the mint extends the allowlist without
  introducing new content.
  <!-- __s259_changelog_registry_v1__ -->
- 5.77.0 carries a release-VSA waiver with backfill pending. The in-flight
  exemption that covered it lapsed when this version was bumped, revealing
  that v5.77.0 shipped without a release-vsa directory. This is the same
  waive-then-backfill step 5.72.0, 5.72.1, 5.73.0 and 5.73.1 completed;
  removal of the waiver is enforced by a companion test once a directory
  exists.
  <!-- __s259_changelog_vsa_waiver_v1__ -->


## [5.77.0]  <!-- __s256_changelog_v5_77_0__ -->

### Added

- NOUS-TRACE runtime evidence, merged from the `nous-trace` arc
  (S249-S253). A Producer bridge (`trace_bridge.py`) emits a signed,
  hash-chained per-event trace with Merkle checkpoints. The composite
  `both` anchoring backend carries a Rekor v2 transparency-log leg and an
  RFC 3161 leg over the same signed checkpoint root; under `both` the
  rekor leg MUST NOT carry its own token, because two genTimes in one
  anchor leave the SPEC 10.3 binding time undeterminable. The reference
  Verifier (`trace/reference/verifier.py`) and the copy embedded in every
  emitted dossier re-evaluate each recorded policy verdict from its signed
  assignment record, offline, with `cryptography` and the standard library
  only. 13 conformance vectors pin the behaviour. A `both` anchor
  EVIDENCES transparency-log membership and trusted time; it proves
  nothing. NOUS remains a monitor: an adverse verdict is reported and
  exits 0, and only a tamper finding fails closed. See `trace/SPEC.md`
  revision 0.2.5-draft.  <!-- __s256_changelog_trace_arc_v1__ -->
- `trace_bridge` and `uds_signer_client` registered in `pyproject.toml`
  py-modules and in the `scripts/release.py` wheel-content gate.
  `compiled_trace` ships in the wheel and imports `trace_bridge` on its
  opt-in `evidence_pack` path, which imports `uds_signer_client` in turn
  when a signer socket is supplied. Neither module was packaged, so an
  installed wheel raised ModuleNotFoundError on a documented parameter.
  Both sites move in one change: a module registered in only one of them
  is the exact defect the wheel gate exists to catch.
  <!-- __s256_changelog_rule9_v1__ -->


## [5.75.0]  <!-- __s232_changelog_v5_75_0__ -->

### Added

- Santander mech-gov DecisionResult evidence adapter (opt-in, DARK behind
  `NOUS_SANTANDER_ADAPTER`). Consume-only: parses a `DecisionResult.to_dict()`
  JSONL line by key (never imports the mech-gov package) and emits a signed
  decision-structural payload plus two digests (upstream, projection) and an
  optional Rekor v2 anchor of the entropy nonce. The anchor evidences public
  logging and log-ordering of the nonce, not a trusted time; the Rekor leaf
  digest equals sha256(nonce) equals the upstream e3_nonce_hash. Hashes-not-raw,
  interop-not-production, evidences never proves, monitor not guard. See
  `docs/SANTANDER_ADAPTER.md`.  <!-- __s216_changelog_santander_adapter_v1__ -->

- Two durable release gates in `scripts/release.py`, closing the class this
  release is named for: a mechanism that is not wired into the release path
  rots, and it rots silently.
  - `phase_registry_coverage` REFUSES a release whose offline-verifier
    template digests are not covered, for the releasing version, by the
    published verifier-digest registry
    (`website/.well-known/nous/verifier-registry.json`). Offline, no network,
    no key, CI-portable: it recomputes `ndec.canonical_verifier_digests()` and
    compares. The registry MINT stays an operator ceremony (persistent key +
    Rekor anchor) and is never automated inside the pipeline -- one
    irreversible action per gate. The pipeline carries the gate; the operator
    makes it green. Versions below the gate's introduction are waived rather
    than retro-minted.
  - `phase_claim_lint` REFUSES a release carrying any claim-boundary violation
    (`scripts/claim_lint.py --config claims.toml --root .`). The gate is
    NECESSARY, NOT SUFFICIENT: it EVIDENCES conformance to the declared
    convention and PROVES nothing about the tree. Blind spots 2, 3 and 6 are
    live and documented in `docs/CLAIM_LINT.md`; hand adjudication, not the
    tool, caught the README and table-header sites fixed in this release.

### Fixed

- Honest boundary, prose surfaces. Thirteen sites across `docs/REKOR_ANCHOR.md`,
  `website/blog/index.html`, and `README.md` used a reserved proof word for what
  an Ed25519/ECDSA signature check or a sha256 comparison actually delivers. A
  signature EVIDENCES that the holder of a key signed the bytes; the name-to-key
  binding is operator-asserted (NOUS runs no CA and certifies no identity); a
  hash match is IDENTITY, not proof. The Z3 and
  Farkas legs, every "does not prove" disclaimer, and the Rekor "inclusion
  proof" noun were left untouched: a true claim stated weaker than it is, is
  the same defect reversed.
- The verifier-digest registry, stale since 5.56.0, is re-minted for this
  release and anchored, restoring the cross-version trusting-trust branch that
  had been unreachable for every dossier emitted in eighteen releases.


## [5.72.1]  <!-- __s256_changelog_v5_72_1__ -->

### Changed

- Migrated runtime LLM call sites, templates, and tests from the retiring
  DeepSeek `deepseek-chat` alias to `deepseek-v4-flash` with thinking disabled,
  preserving the prior non-thinking semantics. Added the `deepseek-v4-flash`
  pricing entry. The `deepseek-chat` and `deepseek-reasoner` aliases retire
  2026-07-24 15:59 UTC.  <!-- __s217_changelog_deepseek_v4flash_v1__ -->


## [5.67.0]  <!-- __s180_changelog_v5_67_0__ -->

### Added

- User-facing checkpoint verification. `nous continuity verify` now accepts
  `--log-key`, `--witness-key`, and `--witness-name`. With `--log-key`, the
  command verifies the C2SP tlog-checkpoint head: the RFC 6962 Merkle root over
  the ledger link digests (Lock 1, head-fixity), the opt-in Farkas budget
  envelope (Lock 2, `sum(declared caps) <= B`, proven offline in rational
  arithmetic), the S180 in-tree budget-commitment leaf, and -- with
  `--witness-key`/`--witness-name` -- the independent timestamped 0x04 witness
  cosignature. Verification delegates to the canonical zero-NOUS offline
  verifier, so the in-process verdict equals a hand-run verifier by
  construction (no logic duplication). Without `--log-key`, the in-process
  ledger walk is byte-identical to prior behavior. `--witness-key` without
  `--witness-name` fails closed: the Ed25519 0x04 cosignature signed message
  does not bind the cosigner name, so the verifier must pin it.


## [5.58.0]  <!-- __s159_changelog_v5_58_0__ -->

### Added

- SLSA Provenance v1 over the release artifacts (build leg). The release
  pipeline now emits a DSSE-wrapped in-toto Statement v1 carrying a
  `https://slsa.dev/provenance/v1` predicate over the built wheel and
  sdist (sha256 subjects), Ed25519-signed by a dedicated builder key
  (`~/.local/share/nous/keys/provenance_signing.key`, cryptographically
  distinct from the VSA verifier key: separation of duties). The build is
  honestly labeled SLSA Build Level 1 -- an ad-hoc, operator-run
  `scripts/release.py`, neither hosted nor isolated (`buildType`
  `https://nous-lang.org/buildtypes/release-script/v1`, `builder.id`
  `https://nous-lang.org/builders/release-script-adhoc/v1`,
  `slsaBuildLevel` 1). `phase_provenance` writes
  `dist/nous_lang-<version>.provenance.intoto.json` on `--build` and
  `--upload`; a new `--anchor` flag additionally submits the canonical
  statement to Sigstore Rekor v2 and writes a `.provenance.rekor.json`
  sidecar (opt-in; the default run is hermetic). Evidences build
  composition; does not prove builder integrity, hermeticity, isolation,
  or source-to-artifact reproducibility. No PROVES leg, no guard. See
  `docs/SLSA_PROVENANCE.md`.

## [5.57.0]  <!-- __s158_changelog_v5_57_0__ -->

### Added

- Cross-party VSA key resolution via the logged verifier registry. The
  offline VSA verifier (`verify_vsa_offline.py`) can now resolve its
  trusted signing key from a bundled `verifier-registry.json` by
  `verifier_id`, after Ed25519-verifying that registry against a pinned
  operator key. The registry Sigstore Rekor v2 anchor travels in the
  bundle but is not re-derived in the stdlib-only verifier (toolchain-
  tier). `nous vsa emit` gains `--registry PATH` (bundle a verified
  registry; bake its operator key into the verifier as defense-in-depth)
  and `--no-inline-pin` (registry-only mode: emit a verifier with no
  inline key, so a consumer must resolve it from the logged allowlist).
  Conflict policy is hard-fail-on-disagreement, enforced at emit time
  and at verify time.

### Changed

- `verifier_registry.build_registry` accepts an optional `verifier_pins`
  array (`verifier_id` -> raw Ed25519 `public_key_b64`), drop-when-empty
  so prior signed registry bodies stay byte-identical. The published
  5.56.0 registry was re-anchored to Rekor v2 (log2025-1, log_index
  5223328) to carry the VSA verifier identity pin.

### Security

- Registry resolution EVIDENCES logged-allowlist membership of the VSA
  identity via Ed25519 plus the published Rekor v2 anchor; it does not
  impart verifier correctness. A verifier provisioned with neither an
  inline pin nor a registry pin fails closed.

## [5.56.0]  <!-- __s157_changelog_v5_56_0__ -->

### Added

- SLSA Verification Summary Attestation (VSA): `nous vsa emit` builds a
  DSSE-wrapped in-toto Statement v1 (`predicateType
  https://slsa.dev/verification_summary/v1`, `slsaVersion 1.1`) over an
  already-signed manifest, trace, and conformance certificate, signs it
  with a persistent NOUS VSA key, and writes a self-contained bundle: the
  input artifacts, `vsa.intoto.json`, and a portable
  `verify_vsa_offline.py`. `nous vsa verify` runs that emitted verifier
  against a temp copy of the bundle (single-source, non-mutating). The
  offline verifier is zero-trust: it re-derives the conformance verdict
  from the eight certificate obligations and rejects a lying
  `verificationResult`, recomputes every input digest by the canonical
  file-strip method, verifies the DSSE envelope against a pinned key, and
  re-checks any carried coverage Farkas certificate with pure rational
  arithmetic. The coverage Farkas leg PROVES policy coverage offline; the
  eight obligations, the codegen leg, and the cost cap EVIDENCES.
  EVIDENCES that a verification occurred over named artifacts with a
  re-derivable verdict; does NOT attest that the run executed and adds no
  new trust root (the artifact signatures and the Farkas math remain the
  root). See `docs/NOUS_VSA.md`.

### Changed

- CLI grows the `vsa` root command (`emit`, `verify`); health
  `cli_commands` count 55 -> 56.

### Deferred

- VSA `verifier.id` registry pin and offline-template digest pin
  (cross-party trusted-key resolution) are deferred to the Rekor-anchoring
  arc; they require an anchored key and are not faked as a signed-tier-only
  shortcut.

## [5.55.0]  <!-- __s156_u6_changelog_v5_55_0__ -->

### Added

- Offline-checkable codegen leg: `codegen_sha256` is promoted from a
  trace-only field to a signed first-class leg of the Manifest and the
  conformance Certificate, with a dedicated conformance obligation
  `codegen_binding_ok` (decoupled from `binding_ok`) and an independent
  sha-equality check in the portable offline verifier. A third party now
  confirms the codegen leg with `cryptography` + Python stdlib alone, no
  toolchain: the certificate, trace, and manifest must name one compiled
  program. The offline check does not trust the recorded
  `codegen_binding_ok` bool; it re-derives the equality and fails closed.
  Manifest uses drop-when-None (prior signed Manifests byte-identical);
  the Certificate bumps schema v3 -> v4 with schema-gated canonical
  bodies (prior signed Certificates byte-identical). EVIDENCES that a
  trace names the exact compiled program offline; program re-derivation
  remains the online path and execution attestation remains out of
  scope. See `docs/CODEGEN_BINDING.md`.

### Changed

- Conformance Certificate schema v3 -> v4: adds `codegen_sha256` and the
  `codegen_binding_ok` obligation (eight obligations at v4). The codegen
  check moved out of `binding_ok` into its own obligation (axiom 8: no
  silent merge across discriminators).

## [5.54.0]  <!-- __s155_u6_changelog_v5_54_0__ -->

### Added

- Codegen-digest binding: runtime traces now carry an optional fourth
  subject leg `codegen_sha256` (sha256 of
  `generate_python(parse_nous(source))`, the exact artifact the run
  harness compiles and executes). The run path stamps it; `nous
  conformance verify --source` re-derives it with the shared
  `run_shas.compute_codegen_sha256` and folds an equality check into the
  `binding_ok` obligation, so a trace declaring a codegen digest the
  source does not re-derive fails binding. Version-independent (the
  generated header carries no version, timestamp, or nonce; the
  57-template byte-identity harness pins the codegen logic) and
  drop-when-None (every prior trace stays byte-identical). EVIDENCES
  that a trace names the exact compiled program; does NOT prove the run
  executed (execution attestation is out of scope) and is online-only
  (the offline portable verifier and the manifest/certificate do not yet
  carry the leg). See `docs/CODEGEN_BINDING.md`.

### Fixed

- `sign_trace` reconstructed the signed `TraceEnvelope` from a
  hand-enumerated field list that omitted the stratified-trust triple
  and inference receipts: signing computed the signature over the full
  canonical body, then returned an envelope missing those fields, so
  every signed witnessed-run trace failed its own
  `verify_trace_signature`. `sign_trace` now reconstructs from
  `TraceEnvelope.model_fields`, overriding only `signature`, so no field
  can be silently dropped.

## [5.53.0]  <!-- __s154_u4b_changelog_v5_53_0__ -->

### Added

- Decision-ledger per-action quorum section: `nous governance ledger` now
  emits one row per `gated_action` event (no suppression of K=1 or
  single-approver rows) reporting `valid_distinct_approvers` (counted by
  the verifier's exact rule via the new shared
  `conformance.count_distinct_approving_keys`), approver key fingerprints,
  the distinct decision verbs seen, and `k_declared`.
- `nous governance ledger --source <file.nous>` (with `--prices` /
  `--margin`) re-derives the SMT spec and attaches the declared quorum K
  per gated action ONLY when the re-derived `smt_spec_sha256` matches the
  trace; any mismatch or reproduction failure refuses with a non-zero exit
  and no ledger output.
- `LedgerReport.quorum` (`QuorumBreakdown` rows);
  `build_ledger`/`build_ledger_from_path` accept an optional
  `quorum_by_action` map (default None => K unknown / `K=?`).

### Changed

- `conformance`: obligation #5 distinct-approver counting factored into the
  shared `count_distinct_approving_keys` helper (behavior byte-identical;
  K=1 and all prior quorum paths unchanged), so the ledger's presented
  count and the verifier's enforced count are one definition, not two.
- `docs/DECISION_LEDGER.md`: new Quorum section (count semantics, `--source`
  binding, honest distinct-KEY-vs-distinct-PERSON bound); README xref
  refreshed.

### Honest boundary

- `valid_distinct_approvers` counts distinct signing KEYS (the cryptographic
  floor), never natural persons (unprovable; one person may hold several
  keys). `K met` is a verdict and is NOT emitted by the ledger; run
  `nous verify` for the conformance verdict. The ledger presents; it does
  not adjudicate.

## [5.52.0]  <!-- __s153_u2_6_changelog_v5_52_0__ -->

### Added

- Gated-action quorum threshold: `law gated(<action>, K)` requires K
  distinct approving Ed25519 keys among an event's `authorization` and
  `co_authorizations`. Threaded through grammar, AST (`LawGatedNode.quorum`),
  parser, validator (`GA003`), `SMTSpec.gated_quorums` (K>1 folded into
  `smt_spec_sha256`, tamper-evident), and conformance obligation #5
  (`authorization_ok`). Multisig evidence model (K independent
  standalone-verifiable signatures), not threshold signatures, so approver
  identity is preserved. K = 1 is byte-identical to plain `law gated`.
  General dual-control / segregation-of-duties primitive; Article 14(5)
  four-eyes is one instance, not a general compliance claim.
- `TraceEvent.co_authorizations` carrier for quorum co-approvers
  (`Optional[list]`, drop-when-None, byte-identical for existing traces).

### Changed

- `docs/GATED_ACTIONS.md`: new Quorum section. Legacy
  `law RequireApproval = true` documented as deprecated vs first-class
  `gated(...)`.


<!--
  Add bullets here under the headings below as work lands on `main`
  between releases, then promote into a versioned heading at release.
  Headings (Keep a Changelog 1.1.0): Added / Changed / Deprecated /
  Removed / Fixed / Security.
-->

## [5.51.0] - 2026-06-17  <!-- __s152_changelog_v5_51_0_v1__ -->
### Added
- Decision-ledger presentation view (`decision_ledger.py`, stdlib +
  pydantic): tallies a signed trace's recorded authorization decisions
  (approved/denied/overridden distribution, distinct-principal diversity,
  timestamp span, per-action breakdown) for an auditor's own
  rubber-stamping review.
- `nous governance ledger <trace.json>` CLI view (text and `--format
  json`); a sub-command of `governance`, adds no top-level CLI command
  (cli_commands stays 55).
- docs/DECISION_LEDGER.md reference.
### Notes
- Presentation only: the ledger does NOT verify signatures, prove any
  decision correct or authorized, score oversight meaningfulness (no such
  standard exists -- Green 2021), or gate a verdict. Run `nous verify` for
  the cryptographic proof that each decision is bound to its exact (seq,
  action, proof envelope). A denial/override is oversight exercised, not a
  violation.
- No codegen/runtime change; offline-verify property (cryptography + z3 +
  stdlib) intact.

## [5.50.0] - 2026-06-17  <!-- __s151_changelog_v5_50_0_v1__ -->
### Added
- Authorization decision surface (approve/deny/override) on the gated-action
  attestation, for EU AI Act Article 14(4)(d) human oversight (disregard/
  override/reverse). `AuthorizationAttestation` gains a signed `decision`
  verb; `conformance.sign_gated_decision()` signs it. An asymmetric preimage
  keeps `approved` byte-identical to the prior (v1) approval path -- every
  existing attestation and trace is unchanged -- and folds the verb into the
  signed bytes for refusals, so an approval cannot be replayed as a refusal
  nor a refusal stripped to an approval. `decision` drops to default in
  canonical/persisted serialization, preserving byte-identity of legacy
  traces. Conformance obligation #5 reads the verb; a valid signed decision
  (approve or refuse) satisfies it -- a denial is oversight exercised, not a
  violation. See `docs/AUTHORIZATION_RUNTIME.md`.
### Changed
- PYTEST_FLOOR 1792 -> 1817 (25 new authorization-decision teeth across the
  decision-surface unit and the conformant-gated-run end-to-end unit).
### Security
- The decision verb is cryptographically bound: a tampered decision label on
  a gated_action attestation fails conformance obligation #5 in either
  direction. Honest boundary: this evidences that a named principal recorded
  a decision bound to (seq, action, proof envelope); it does NOT prove the
  decision correct, the principal authorized, or the oversight meaningful,
  and does not evidence whether a refusal was honored at runtime
  (enforcement is a guard, out of scope).

## [5.47.0] - 2026-06-17  <!-- __s148_changelog_v5_47_0_v1__ -->
### Added
- Verifier-digest registry (`verifier_registry.py`): a signed, optionally
  Rekor-v2-anchored static allowlist mapping each official
  `VERIFY_OFFLINE_PY*` dossier-verifier template (by name and emitting NOUS
  version) to its sha256, across versions. Two honest tiers: `signed`
  (NOUS-authored cross-version allowlist) and `logged` (publicly logged,
  append-only, via a hashedrekord inclusion proof and checkpoint over the same
  canonical body). Composes `verify_rekor_v2_anchor`; no new Rekor crypto.
- `nous ndec verify --registry PATH`: on a local canonical miss, a logged-tier
  registry confirmation closes trusting-trust across NOUS versions and lets
  `--strict-canonical` pass. Signed-tier alone does not satisfy
  `--strict-canonical`. Default (no `--registry`, empty registry-key pin) is
  byte-identical to prior behaviour.
- `scripts/publish_verifier_registry.py` (operator ceremony, not wheel-shipped):
  `build` serializes this install's local allowlist into the registry and signs
  it with an operator-supplied Ed25519 key (never auto-generated), `--merge`
  accretes across versions; `anchor` is the deferred live Rekor v2 step.
- `docs/VERIFIER_DIGEST_REGISTRY.md`.
### Security
- The registry turns "monitors, not guards" on NOUS's own authority: at the
  logged tier the set of digests NOUS declares official is publicly logged and
  append-only, so a third party detects via a standard Rekor monitor if NOUS
  ever blesses a digest it should not. Honest boundary: registry membership
  evidences officially-published (and, at the logged tier, publicly-logged)
  template provenance; it does not prove the verifier correct, the decision
  correct, or compliance. No production registry signing key is pinned and no
  live anchor ships; mechanism and conformance proven, publish deferred.

## [5.46.0] - 2026-06-17  <!-- __s147_changelog_v5_46_0_v1__ -->
### Added
- `.ndec` portable proof-carrying decision attestation: wrap a signed
  NOUS dossier in a DSSE envelope over an in-toto v1 Statement with a
  NOUS decision predicate. A single ZIP an external reviewer verifies
  offline with `python3 verify_ndec.py` (cryptography only, no NOUS
  install) or `nous verify <file>.ndec`. Media type
  `application/vnd.nous.decision+zip`.
- `nous ndec build <dossier-dir>` and `nous ndec verify <file>.ndec`
  (cli_commands 54 -> 55); `nous verify` detects a `.ndec` path and
  dispatches to the installed verifier.
- `ndec.build_ndec` / `ndec.verify_ndec_file`: deterministic ZIP_STORED
  container, fail-closed DSSE envelope + subject + artifact binding.
  The carried dossier verifier (`verify_offline.py`) is pinned via
  `verify_offline_sha256` in the SIGNED predicate, so tampering with it
  breaks the binding.
- Canonical-verifier allowlist: the installed verifier confirms the
  carried `verify_offline.py` is an unmodified official NOUS template by
  exact-sha membership, closing the trusting-trust gap even against a
  malicious signer. `nous ndec verify --strict-canonical` refuses
  anything not confirmed canonical; otherwise the verdict degrades
  honestly to a signature-pinned-only statement.
### Security
- `.ndec` verification is zero-trust and fail-closed: a doctored carried
  verifier is caught by the signed predicate pin; a non-canonical
  verifier is reported as not-confirmed-canonical rather than silently
  trusted.
### Notes
- Honest boundary unchanged: `.ndec` PROVES the declared cost/coverage
  envelope (z3 / Farkas) and EVIDENCES provenance plus issuer
  non-tampering (Ed25519). It does NOT prove decision correctness, legal
  sufficiency, or regulatory compliance. A cross-version Rekor-anchored
  verifier-digest registry is proposed, not yet shipped.

## [5.45.0] - 2026-06-16  <!-- __s146_changelog_v5_45_0_v1__ -->
### Added
- Vendor receipt scheme `phala_response_sig_v1`: verify a genuine redpill /
  Phala TEE enclave signature offline. Appends to the attestation vocabulary
  (`scheme`; `pubkey_alg` gains `ecdsa_secp256k1_keccak`); adds Optional
  `vendor_request_sha256` / `vendor_response_body` to InferenceReceipt
  (drop-when-None; pre-S146 traces byte-identical).
- `verify_phala_receipt_signature`: zero-trust, fail-closed secp256k1 +
  EIP-191 Keccak verification primitive. `_verify_phala_response_sig_v1`
  re-derives token usage from the signed response body (transitive
  count-binding) and delegates signature checking to the primitive.
- `keccak_lite`: vendored pure-Python Keccak-256 (KAT-pinned), keeping the
  offline verifier free of new dependencies.
- `scripts/capture_phala_receipt.py`: deterministic, self-validating redpill /
  Phala receipt capture tool (httpx).
- Tier-A golden conformance vector: a genuine published redpill enclave
  receipt verifies offline through the production primitive
  (tests/test_s146_phala_golden.py).
- docs/ATTESTATION_RECEIPT.md section 8.
### Changed
- `verify_trace_attestation` is now per-scheme: the ed25519
  `pinned_tee_key_v1` path is unchanged (byte-identical verdicts); the new
  phala branch is additive.
- PYTEST_FLOOR 1670 -> 1709.
### Security
- The phala verifier is fail-closed on tamper, foreign key, replay, malformed
  input, and any token-count mismatch. No production pin ships:
  `strict_no_test` refuses test pins; a real pin awaits the trust-root
  ceremony plus DCAP verification of a live enclave.

## [5.44.0] - 2026-06-16  <!-- __s145_changelog_v5_44_0_v1__ -->
### Added
- Attestation-receipt verification: `provider_token_integrity="tee_attested"`
  is now emittable and offline-verifiable. An offline-verifiable, provider-
  signed inference receipt -- pinned via a NOUS-signed Attestation Pinning
  Record (APR) to a specific enclave measurement -- closes trust link 3
  (runtime-to-provider) for the TEE case. New module `attest_apr.py` (APR
  model, canonical sorted-keys compact JSON, Ed25519 sign/verify, trust-root
  load-or-fail with NO auto-generation, zero-trust fail-closed
  `verify_trace_attestation`). New per-llm_call `InferenceReceipt` on
  `TraceEnvelope` (Optional, drop-when-None, byte-identical to pre-S145
  traces). Reference: docs/ATTESTATION_RECEIPT.md.
- Explicit trust-root keygen ceremony (`scripts/gen_trust_root.py`): a one-time
  operator action that refuses silent overwrite and prints and records the
  public-key fingerprint for pinning. A long-lived trust root is never created
  as a side effect of import, install, or patch execution.
- `nous conformance verify` gains `--apr` (repeatable) and `--attest-root`;
  `--require-attestation` now gates on a verified receipt with a strict
  no-test-pin production mode.
### Changed
- conformance `verify_conformance`: the `tee_attested` precondition is now
  refuse-unless-verified (was unconditional refuse). Positional callers are
  unchanged; the new `aprs` and `attest_trust_root_public_key` parameters are
  keyword-only and default to None.
### Security
- The token-count binding catches a validly-signed receipt that under-reports
  usage (the receipt usage must equal the event tokens, re-derived by the
  verifier). Honest boundary preserved: first-party unsigned-usage APIs stay
  `unattested`; S145 seeds only a test key, with no production or vendor pin
  until a real hardware attestation ceremony issues one.

## [5.43.0] - 2026-06-15  <!-- __s144_changelog_v5_43_0_v1__ -->
### Added
- Witnessed-run evidence, a second evidence type alongside the
  deterministic cost envelope. The live runtime path now finalizes a
  signed TraceEnvelope carrying the real provider-reported token counts
  of an actual run (`mode=live`); a dry-run stays envelope. The envelope
  carries an explicit, signed trust triple -- `evidence_kind`,
  `cost_binding`, `provider_token_integrity` -- folded into the canonical
  body. Absence of the triple is the canonical envelope form, so every
  pre-S144 trace and signature is byte-identical. Vocabulary is frozen in
  docs/STRATIFIED_TRUST_DESIGN.md; S144 emits witnessed_run / realized /
  unattested.
- Stratified-trust verifier enforcement (fail-closed, zero-trust): the
  conformance verifier re-checks trust-vocabulary well-formedness,
  cross-consistency (`cost_binding=realized` iff
  `evidence_kind=witnessed_run`), and refuses `tee_attested` unless a
  verifier-checked inference receipt is attached (none exists in this
  build, so tee_attested is refused fail-closed). The trust tier is not an
  obligation and does not change obligation #4 math.
- Conformance certificate mirrors `cost_binding` and
  `provider_token_integrity` under certificate schema version 3. Existing
  schema-2 certificates exclude the new fields from their canonical body,
  so every prior certificate signature still verifies.
- `nous conformance verify --require-attestation`: fails the verdict unless
  `provider_token_integrity == tee_attested`. Default reports the tier and
  does not gate.
- Verifier converse guard (S143): an event whose action is in the
  re-derived signed gated set but whose kind is not `gated_action` is
  refused as trace tampering, closing the hand-built mislabeling evasion
  left open after S142.
- New docs: docs/WITNESSED_RUN_EVIDENCE.md (two evidence types, the
  three-link trust chain, honest boundary) and
  docs/STRATIFIED_TRUST_DESIGN.md (frozen vocabulary + serialization
  contract). ANNEX_IV_MAPPING honest-boundary note extended to point at
  the now-explicit provider-token-integrity declaration.
### Changed
- CERTIFICATE_SCHEMA_VERSION 2 -> 3 (trust mirror). PYTEST_FLOOR 1636 ->
  1641 (S143) -> 1651 (S144).

## [5.42.0] - 2026-06-15  <!-- __s142_changelog_v5_42_0_v1__ -->
### Added
- Runtime gated-action emission: the conformance trace recorder now
  routes every occurrence whose action label is in the signed gated
  set (`SMTSpec.gated_actions`) to `kind=gated_action` instead of
  `kind=message`, so an honest runtime labels every gated occurrence
  with no manual step. New `run_shas.compute_run_gated_actions(source)`
  derives the set from the same `emit_smt` path that produces
  `smt_spec_sha256` and that the verifier re-derives, so producer
  emission and verifier check agree by construction; wired into both
  compiled-path recorder build sites (`compiled_trace.py`,
  `nous_ast_runner`). `TraceRecorder.__init__` gains an optional
  `gated_actions` parameter (default empty, byte-identical to prior
  traces). Closes the honest-but-careless issuer: a `gated_action`
  event without a valid approver attestation fails conformance
  obligation #5. PYTEST_FLOOR 1620 -> 1636.
### Changed
- Documented honest boundary in `docs/GATED_ACTIONS.md` and
  `docs/RUNTIME_CONFORMANCE.md`: runtime emission closes the careless
  case; the malicious case (a hand-built trace mislabelling a gated
  action as `message`) remains open until the trace is bound to signed
  instrumentation via a codegen digest -- a separate arc.

## [5.41.0] - 2026-06-14  <!-- __s141_changelog_v5_41_0_v1__ -->
### Added
- `law gated(<action>)` world construct: declare which actions require an
  approver attestation, in the signed source. New `GATED` grammar token and
  `law_decl_gated` rule; `LawGatedNode` AST node and `WorldNode.gated_actions`;
  validator checks GA001 (gated actions but no `events { ... }` block) and
  GA002 (gated label not in the event alphabet). See `docs/GATED_ACTIONS.md`.
### Changed
- Conformance obligation #5 (authorization) now reads the gated-action set
  from the signed, re-derived SMT spec (`SMTSpec.gated_actions`, folded into
  `smt_spec_sha256` as sorted, de-duplicated `GA:` lines) instead of the
  unsigned, tamperable `proof_assumptions` sibling. This closes the
  advisory-`gated_actions` completeness hole documented in
  `docs/RUNTIME_CONFORMANCE.md`: a tampered sibling can neither remove gating
  (a no-attestation gated event still fails) nor add it (an undeclared gated
  event still refuses). The completeness counterpart to the S139 presence
  proof. Empty gated set is byte-identical to prior specs (regression harness
  0 diffs); `serialize()` is unchanged (gated actions emit no solver
  assertions).
- PYTEST_FLOOR 1605 -> 1620 (+15 S141 gated-action teeth: validator 6, emit 6,
  conformance completeness 3).

## [5.40.0] - 2026-06-14  <!-- __s140_changelog_v5_40_0_v1__ -->
### Fixed
- Conformance obligation #5 (authorization) was unsatisfiable, not
  vacuously-true-by-design. Its attestation preimage was the canonical trace
  body (trace.canonical_body_bytes() + seq), which embeds each event's own
  attestation signature -- a self-referential preimage with no Ed25519 fixed
  point, so no verifying attestation could ever be constructed and the
  positive path had never run. Replaced with a domain-separated,
  envelope-bound, identity-bound preimage that EXCLUDES the attestation's own
  signature: `nous-gated-action-approval:v1|<smt_spec_sha256>|<seq>|<action>|<principal_id>`.
  Binds the exact decision (seq, action), the approver (principal_id), and
  the exact proof envelope (smt_spec_sha256); changing the envelope sha or
  the action breaks verification (anti-replay across worlds). Orthogonal to
  canonical_body_bytes, so every existing trace signature and conformance
  certificate stays byte-identical. Honest scope: proves presence + binding +
  identity for trace-LABELLED gated actions; does NOT prove labelling
  completeness (gated_actions is read from the advisory, unsigned
  proof_assumptions sibling) nor key-trust (proves SOME key bound to the
  principal_id label signed, not the RIGHT key). See
  docs/RUNTIME_CONFORMANCE.md.
### Added
- conformance.py public signer `sign_gated_action(...)` and preimage helper
  `_attestation_preimage(...)`; no issuer-side signer for gated-action
  approvals existed before, which is why obligation #5's positive path was
  never exercised.
- scripts/rule0.sh: tracked, auto-enumerating RULE 0 session-startup runner.
  Computes git rev-list --count <latest-tag>..HEAD and lists every commit
  since the tag, so seal-count drift can no longer be undercounted by hand.
### Changed
- PYTEST_FLOOR 1597 -> 1605 (+8: S139 authorization obligation #5 teeth
  in tests/test_s139_authorization_obligation.py).

## [5.39.0] - 2026-06-14  <!-- __s138_changelog_v5_39_0_v1__ -->
### Changed
- Blocking-net full-mode offline chain verifier now re-proves prior-link
  coverage. The emitted build_chain_net_verifier output previously proved
  current-link coverage, hop monotonicity (T_prev subset-of T_cur), and
  net containment (net_prev subset-of net_cur), but took every PRIOR
  link's blocking-net coverage on the issuer signature. It now re-runs the
  zero-trust coverage proof (net_prev superset-of T_prev) on every prior
  link using artifacts full mode already carries (per-link sha-gated
  source + sha-gated cert), catching an issuer-signed prior link that
  ships a sha-consistent gapped or forged Farkas certificate. No new
  carried artifact; full mode only; additive. Chains without per-link
  certs are vacuous (no false positive on legitimately-issued chains).
- PYTEST_FLOOR 1587 -> 1597 (+10 tests: S136 Annex IV gap-witness refuse,
  S137 prior-link coverage teeth).

## [5.38.0] - 2026-06-13  <!-- __s135_changelog_v5_38_0_v1__ -->

### Added
- Annex IV evidence-map sidecar for dossiers. `nous dossier --annex-iv-map`
  (default off) emits a signed `annex_iv_map.json` indexing the nine EU AI
  Act Annex IV technical-documentation items to the evidence artifacts the
  dossier already carries (manifest.json, source.nous, coverage sidecars),
  each reference bound by file-bytes sha256, the whole map bound to the
  dossier by the manifest canonical-body sha256 and signed Ed25519. A
  standalone `verify_annex_iv_map.py` is emitted alongside: it re-runs all
  four checks offline with `cryptography` + stdlib only (no NOUS install)
  -- map signature, dossier binding, per-reference presence and integrity,
  and indexing completeness with clause coherence. The sidecar is an
  orthogonal evidence index; it is never folded into `verify_offline.py`,
  and is refused on a coverage-gap-witness (refutation) dossier.
  Boundary, stated in the verifier verdict: it proves presence +
  authenticity + indexing of declared evidence, NOT legal sufficiency and
  NOT that any file satisfies its Annex IV item. Default off keeps every
  existing dossier byte-identical.
- New module `annex_iv_map.py` (build + verify + standalone-verifier
  builder), registered in the wheel content gate.

### Changed
- PYTEST_FLOOR 1557 -> 1587 (+30 tests across the Annex IV map arc).

## [5.37.0] - 2026-06-12  <!-- __s134_changelog_v5_37_0_v1__ -->

### Added
- End-to-end coverage-gap-witness dossiers: the witness primitive is now a
  full produce -> package -> verify pipeline with zero issuer trust.
  `nous verify --gap-witness` (with `--coverage-threshold`) issues a
  REFUTATION dossier when a coverage obligation is not proven: it finds a
  rational point in the threshold region that escapes every blocking signal
  (exact Fourier-Motzkin, no solver), serializes the witness, and binds it
  into the signed manifest as `source_kind="gap-witness"` +
  `gap_witness_sha256`. `build_dossier` packages such a manifest -- carrying
  `coverage.gapwitness.json` under its sha gate -- and emits a self-contained
  `verify_offline.py` that re-derives the gap from the signed `source.nous`
  by rational arithmetic alone (stdlib + `cryptography` for the Ed25519
  signature), printing `VERDICT: REFUTATION` on success. A verified
  gap-witness proves a coverage gap EXISTS at the carried point; it is not a
  compliance pass, not evidence the agent misbehaves, and not a claim the gap
  is unique or maximal.

### Changed
- The dossier verifier ladder leads with the signed `source_kind`
  discriminator (axiom 8): a `gap-witness` manifest selects the gap-witness
  verifier ahead of any `prior_digest`-keyed chain arm. `build_dossier`
  refuses a `gap-witness` manifest that also declares `prior_digest` (a
  refutation has no chain semantics) or requests a rekor anchor (the
  gap-witness verifier checks an Ed25519 signature only); both are refused
  rather than silently merged. All changes are additive: no existing manifest
  sets `source_kind`, so every prior dossier builds byte-identically.

## [5.36.0] - 2026-06-11  <!-- __s132_changelog_v5_36_0_v1__ -->

### Added
- Coverage-gap-witness: the dual of the policy-coverage Farkas bundle.
  `serialize_gap_witness(threshold_ast, blocking_signals, point)` emits
  a self-contained, JSON-serializable witness -- a concrete rational
  point lying in a DNF disjunct of `T && NOT(B)` (inside the threshold
  region while escaping every blocking signal) -- and
  `check_serialized_gap_witness(doc, threshold_ast, blocking_signals)`
  verifies it offline by rational arithmetic alone, re-deriving the gap
  disjunct set from the supplied ASTs with zero issuer trust. Where the
  Farkas bundle proves NO gap (every disjunct refuted), the witness
  proves a gap EXISTS at a named point; the two are mutually exclusive
  over the same `(T, B)`. The witness proves the point is admitted by
  the threshold and caught by no blocking signal; it does not prove the
  agent misbehaves there, nor that the gap is unique or maximal.

## [5.35.0] - 2026-06-11  <!-- __s127_changelog_v5_35_0_v1__ -->

### Added
- Blocking-net containment for envelope-binding chains
  (`--chain-coverage full`). A full-mode chain dossier carries
  per-link `source.nous` (sha-gated by each link's signed
  `source_sha256`) and one self-certifying blocking-net Farkas
  bundle per non-vacuous hop (`chain/NNN_net.farkas.json`). The
  emitted verifier re-derives the obligation
  `OR(prev_signals) AND AND(NOT cur_signals)` from the two
  authenticated sources -- never from a bundle -- and refutes every
  DNF disjunct with rational arithmetic alone (no solver, no issuer
  trust). This proves the actual blocking net never shrank across
  the chain, re-derived rather than signature-attested: a third
  party verifies offline that every prior link's blocking policies
  are still present (or strengthened) in the current one. Region
  containment over the reals is the unsatisfiability of
  `OR(prev) AND AND(NOT cur)`; within the disjunctive linear
  fragment, Farkas refutation of every disjunct is complete. Net
  shrink, net vanish, and bilinear signals refuse at issuance (the
  verifier would refuse the dossier it ships with). Full mode
  requires `--supersedes`; a full-mode chain must be full from its
  first full link (depth>=2 requires the predecessor to also carry
  per-link sources, else the build refuses). Honest boundary: this
  proves the declared blocking net did not shrink across versions --
  NOT that the system is safer, NOT real-world risk; policies are
  monitors, not guards.

### Changed
- `chain_coverage_mode` discriminator added to the signed manifest
  (drop-when-None; byte-identity of existing manifests preserved).
  The emitted verifier decides full-mode vs threshold-only from this
  signed field, never from file presence (manifest-is-authority). A
  threshold-only chain emits no net files and selects the unchanged
  CHAIN_BUNDLE verifier (byte-identical to v5.34.0).

## [5.34.0] - 2026-06-10  <!-- __s126_changelog_v5_34_0_v1__ -->

### Added
- Hop-containment Farkas bundles for envelope-binding chains. Across a
  re-binding hop, coverage-region monotonicity (region(T_prev) is
  contained in region(T_cur)) is now proven by a hop-containment Farkas
  bundle (chain/NNN_hop.farkas.json) rather than the closed-form
  proportionality check of v5.30.0. Region containment over the reals is
  the unsatisfiability of T_prev AND NOT(T_cur); within the disjunctive
  linear fragment, Farkas refutation of every DNF disjunct is complete,
  so the hop proof is a theorem object. The emitted chain verifier
  (VERIFY_OFFLINE_PY_CHAIN_BUNDLE) re-derives each hop obligation from
  the two links' sha-gated threshold expressions -- never from the hop
  bundle -- and checks it with rational arithmetic alone (no solver, no
  issuer trust).

### Changed
- Boolean-threshold links are now admissible in a chained bundle dossier.
  The S125 issuance gates that refused a boolean threshold without a
  single-comparison threshold_constraint are removed: the hop proof no
  longer needs a single inequality. Region regression is caught at
  ISSUANCE (a satisfiable hop disjunct admits no Farkas witness, so the
  build refuses), matching the admission-control pattern.

### Security
- Hop bundles are unsigned and self-certifying: a forged multiplier
  fails rational arithmetic, an omitted or surplus disjunct fails the
  bijection, a deleted hop file fails closed, and an unexpected hop file
  on a coverage-less hop is refused. Tampering the hop bundle's own
  prev/cur threshold expression fields changes nothing, because the
  obligation is re-derived from the two sha-gated, signature-anchored
  sidecars.

## [5.33.0] - 2026-06-10  <!-- __s125_changelog_v5_33_0_v1__ -->

### Added
- Chain + Farkas DNF bundle composition. A re-binding (envelope-binding
  chain) dossier whose current link carries a boolean blocking net is now
  verifiable offline: the emitted verifier (VERIFY_OFFLINE_PY_CHAIN_BUNDLE)
  re-derives the current link's gap disjunct set from the SIGNED source
  (zero issuer trust, no solver) and walks the prior-link chain, asserting
  coverage-region MONOTONICITY from each link's SIGNED threshold inequality
  (v1 constraints[0] or bundle threshold_constraint). Prior-link coverage
  completeness is NOT re-proven (no per-link source is carried); the honest
  boundary is documented in docs/CHAIN_BUNDLE_COMPOSITION_DESIGN.md.

### Changed
- `nous dossier --supersedes` lifts the S124 unconditional chain+bundle
  refuse: it emits the chain+bundle verifier when the chain carries any
  disjunctive-linear bundle (current link or carried prior) bearing a
  single-comparison threshold_constraint. Plain v1 chains keep emitting the
  v1 chain verifier byte-identically.

### Security
- Boolean-THRESHOLD bundles (no single-comparison threshold_constraint) are
  refused at issuance -- as current link or carried prior -- because region
  monotonicity across a boolean threshold is not computed and the emitted
  verifier would otherwise refuse the dossier it ships with. The verifier's
  monotonicity reader also refuses such a hop defensively (fail-closed).

## [5.32.0] - 2026-06-10  <!-- __s124_changelog_v5_32_0_v1__ -->

### Added
- Farkas DNF bundle for boolean blocking nets (P3b-bool): boolean
  combinations of linear comparisons (&&, ||, !) are now certifiable by
  standard-library rational arithmetic. The gap search T && NOT(B) is
  expanded to disjunctive normal form over the NEGATION; one Farkas
  certificate per disjunct; coverage is PROVEN iff every disjunct is
  refuted. coverage.farkas.json becomes a bundle (fragment
  "disjunctive-linear-bundle") for boolean obligations; v1 single-system
  certificates remain byte-identical for linear obligations.
- Offline bundle verifier: re-derives the disjunct set from the SIGNED
  source (string-aware structural scanner plus a grammar-mirroring
  expression parser, pure stdlib) and requires a bijection -- exactly
  one valid certificate per derived disjunct. Omission, surplus,
  duplicate, substitution, and forged-multiplier bundles FAIL even under
  a valid manifest signature (zero issuer trust; boolean ENUMERATION
  from signed source, never boolean solving).
- coverage_minilang module and an issuance-time cross-derivation gate: a
  bundle is signed only when the text-level derivation reproduces the
  Lark-side disjunct set; divergence drops to z3-only evidence
  (drop-when-None).
- DNF disjunct count bounded (DISJUNCT_BOUND = 64) with a typed REFUSE
  (exponential case-split is never signed unbounded).

### Changed
- `nous verify --coverage-threshold` dispatches through serialize_auto:
  the v1 single-system path is byte-identical; boolean obligations emit
  the bundle.
- Honest boundary: chain + Farkas bundle composition is REFUSED at
  dossier build (the chain verifier checks single-system certificates
  only; carry-forward). var*var stays REFUSED (bilinear, outside
  QF_LRA).

## [5.31.0] - 2026-06-08  <!-- __s129_changelog_v5_31_0_backfill_v1__ -->

### Added
- P3b-multivar: the coverage fragment admits linear scalar
  multiplication (const*var) in threshold and signal expressions, while
  bilinear terms (var*var) stay REFUSED (outside QF_LRA). End-to-end
  through the dossier with a fragment-boundary re-scope.

## [5.30.0] - 2026-06-08  <!-- __s129_changelog_v5_30_0_backfill_v1__ -->

### Added
- Coverage-region monotonicity in the offline chain verifier: per
  re-binding hop where both links declare coverage, region(T_prev) is
  proven contained in region(T_cur) by a closed-form proportionality
  check (later upgraded to hop-containment Farkas bundles in 5.34.0).
- Chain-carry sidecar expansion so prior-link coverage thresholds travel
  with the dossier.
- Verified AI Lending demo page (nous-lang.org/lending.html) for
  FinQuest, with the log-vs-evidence differentiation and a no-trust
  verification panel.

## [5.29.0] - 2026-06-07  <!-- __s129_changelog_v5_29_0_backfill_v1__ -->

### Added
- Envelope-binding chain: a signed `prior_digest` manifest field, a
  `nous verify --supersedes` producer that re-binds a new formation
  envelope to its predecessor by digest, a chain-carrying `build_dossier`
  that ships prior manifests under `chain/`, and an offline chain-walk
  verifier that checks an unbroken signature-valid lineage rooted at
  genesis (six fail-closed conditions), cryptography + stdlib only.

## [5.28.0] - 2026-06-06  <!-- __s129_changelog_v5_28_0_backfill_v1__ -->

### Added
- S118 compiled-path runtime trace attribution: a real soul and a
  zero-token llm_call are attributed on the compiled execution path.

### Changed
- Governance-first public homepage and /runtime.html; softened absolute
  biology/resilience claims to match what the runtime establishes.

### Security
- Removed a Developer backdoor from the public homepage.

## [5.27.0] - 2026-06-06  <!-- __s116_changelog_v5_27_0_v1__ -->

### Added
- Policy-coverage proof now travels inside the signed dossier as
  coverage.smt2 (7th dossier file), bound by two drop-when-None manifest
  fields (policy_coverage_sha256, coverage_smt2_sha256). New flag
  `nous verify --smt --coverage-threshold "EXPR"`. REFUTED coverage fails
  closed: no manifest is written for an unproven coverage obligation.
- Farkas certificate for policy coverage as coverage.farkas.json (8th
  dossier file), bound by coverage_farkas_sha256. The offline verifier
  checks the coverage claim by standard-library rational arithmetic alone:
  no solver, no NOUS install required. z3 becomes an optional second
  opinion rather than the trust path. New module coverage_farkas.py exposes
  serialize_system and check_serialized.

### Changed
- Offline dossier verifier selection: a Farkas-bearing dossier ships the
  arithmetic-only verifier; coverage-only dossiers keep the z3 re-check
  verifier; cost-only dossiers remain byte-identical.

## [5.26.1] - 2026-06-02  <!-- __s129_changelog_v5_26_1_backfill_v1__ -->

### Fixed
- Dossier pricing-canonical hotfix: ship the exact pricing bytes the
  manifest hashes (the dossier now carries the pricing the signed
  manifest commits to).

## [5.26.0] - 2026-06-01  <!-- __s129_changelog_v5_26_0_backfill_v1__ -->

### Added
- Phase 2.0 remedy subsystem close-out: a heal-path digest producer, a
  typed RemedyProof parse-on-read view, a build_run_remedy admissibility
  gate, a TraceEnvelope.remedy_application sibling field, recorded-
  commitment promotion wiring (at most one promotion), and a
  `--apply-remedy` opt-in surface gated on `--consult-memory`. Adds the
  NOUS_MEMORY_BASE_DIR seam.

## [5.25.0] - 2026-06-01  <!-- __s107_changelog_v5_25_0_v1__ -->

### Added
- Deterministic memory consultation (Memory Phase 1). A run may consult
  persistent per-world soul memory and record that consultation INSIDE the
  signed conformance trace: `TraceEnvelope.memory_consultation` pins the
  consulted chain head (a hash-chain commitment to the consulted prefix),
  the producing soul, and the entry count. `nous run --consult-memory`
  (requires `--emit-trace`) opts in; default OFF. NAME-BOUND identity
  (`run_identity.world_sha256` / `producing_soul_sha256`) keeps memory
  identity orthogonal to the run subject binding. Phase 1 is single-soul
  and fail-closed: a multi-soul world refuses with MemoryConsultationError.
- Optional drop-when-None canonicalization for the signed trace: a
  non-consulting trace is byte-identical to prior releases and every shipped
  signature still verifies; the key-agnostic offline verifier accepts both
  consulting and non-consulting traces unchanged, and now surfaces the
  consultation in its summary for auditors.

## [5.24.0] - 2026-05-31  <!-- __s106_changelog_v5_24_0_v1__ -->

### Added
- Persistent per-world soul memory CLI surface: `nous memory init`,
  `nous memory append`, `nous memory verify`, `nous memory reindex`. This makes
  the Phase 0 memory stack reachable: signed hash-chained per-soul entry files
  are the truth, and a rebuildable SQLite index is a derived lens. `init` is an
  explicit per-world signing-key ceremony; writes refuse on an uninitialized
  world; `verify` recomputes the chain and exits 2 on any integrity break.
  Backing modules (`memory_entry`, `memory_keyring`, `memory_store`,
  `memory_index`) were already packaged; this release ships their caller.

## [5.23.0] - 2026-05-31  <!-- __s105_changelog_v5_23_0_v1__ -->

### Added
- Trace transparency anchoring (Rekor v2). A signed `TraceEnvelope` can be
  anchored to the Sigstore Rekor v2 log via
  `trace_anchor.anchor_trace_to_rekor_v2`, reusing the dossier anchoring
  path; the returned
  `RekorAnchorV2` is DETACHED (the frozen signed envelope is unchanged, the
  binding is cryptographic and checked at verify, matching the Sigstore
  detached-bundle convention). `compiled_trace.anchor_compiled_run` is the
  reachable caller: it runs the compiled path, signs the trace, anchors it,
  and returns `(TraceEnvelope, RekorAnchorV2)`. Anchoring an unsigned
  envelope is refused. A third party can now prove a run's trace existed at
  a point in time and was not altered after, in addition to offline
  signature verification.

## [5.22.0] - 2026-05-31  <!-- __s105_changelog_v5_22_0_v1__ -->

### Added
- Compiled-path signed conformance trace. The codegen/compiled runtime
  now emits a signed `TraceEnvelope` (offline-verifiable with
  `cryptography` alone) via the new `compiled_trace.run_compiled_with_trace`,
  using the same nous_trace recorder as the interpreter. Message events
  are recorded at the runtime `ChannelRegistry.send` choke-point
  (`NousRuntime`/`ChannelRegistry` gain an opt-in trace context, no-op by
  default). Message-event parity with the interpreter path is proven by a
  direct-equality test. `llm_call` events and per-soul attribution are
  authoritatively deferred (soul is the reserved `unknown_soul` sentinel).
  Additive: codegen is untouched and the 57-template byte-identity gate
  holds at 0 diffs; signed certificate bytes unchanged.

## [5.21.0] - 2026-05-31  <!-- __s105_changelog_v5_21_0_v1__ -->

### Added
- `POST /v1/run` opt-in dry-run signed trace emission. With
  `emit_trace: true`, a dry-run returns the signed `TraceEnvelope`
  (ephemeral Ed25519, offline-verifiable with `cryptography` alone)
  plus `execution_kind: "dry-run"`; the `execute` branch is tagged
  `execution_kind: "refused"` (live execution not yet wired). A third
  party can now obtain and verify a real run's labelled trace over the
  API without a local install. Additive: `execute_program` gains a
  keyword `trace_capture` (default None -> all callers byte-identical),
  `RunRequest.emit_trace` defaults False; no codegen, signature, or
  signed-certificate change; regression byte-identity held.

## [5.20.1] - 2026-05-30

### Fixed
- `cli_commands` in the `/v1/health` response was a hand-bumped literal
  (46) that had silently drifted from the real root subcommand count
  (52). It is now derived: `cli.build_parser()` is extracted from
  `main()` and `cli.cli_command_count()` returns the live count; a test
  locks the health literal to that count so the two can never diverge
  again. Behavior of `main()` is byte-identical (it now calls
  `build_parser()`); regression byte-identity unaffected.

## [5.20.0] - 2026-05-30

### Added
- Producer-existence for sequence laws. A conformance verdict now lists
  `sequence_vacuous`: laws that passed only because their event never
  occurred in the trace, distinguished from genuinely proven laws. The
  static verifier additionally warns (SEQ-PROD) when a sequence law
  references an event no soul emits via speak. Additive: the
  `_check_sequence_obligations` signature and the signed conformance
  certificate are unchanged; no existing test or fixture affected.

## [5.19.0] - 2026-05-30

### Added
- Action-label binding on the interpreter trace path: a `speak` whose
  message type is declared in `world.events` now stamps that label onto
  the signed trace `action` field (implicit-by-name). Sequence laws
  (before/never_after/leads_to/at_most) now enforce against real runs,
  not fixtures only. Think/llm_call events and undeclared messages stay
  null. No grammar, AST, or codegen change; regression byte-identity held.

## [5.18.0] - 2026-05-30

### Added
- Runtime trace emission on the interpreter path (S103): `nous run
  --emit-trace` produces a signed `TraceEnvelope` (ephemeral Ed25519,
  offline-verifiable). Initial events carried `action=null` (bound in
  v5.19.0).

## [5.17.0] - 2026-05-29

### Added
- `at_most(N, label)` cardinality sequence law.

## [5.16.0] - 2026-05-29

### Added
- `never_after` and `leads_to` ordering sequence laws.

## [5.15.1] - 2026-05-29

### Added
- `docs/SEQUENCE_LAWS.md` and decoupling of `verify-sequence` from
  pricing validity (two post-5.15.0 addenda).

## [5.15.0] - 2026-05-28

### Added
- Phase 2 sequence arc (Stages 2-6), end-to-end: events declaration +
  validator, sequence-consistency SMT emission, Z3 consistency proof,
  runtime sequence conformance (`ConformanceDetail.sequence_ok`), the
  seventh obligation itemized in the signed certificate body (schema
  v1->v2), and the `nous verify-sequence` CLI. cli_commands 45 -> 46.

## [5.14.0] - 2026-05-27

### Added
- `POST /v1/verify-conformance` endpoint and the
  `verify_certificate_from_json` library API.

## [5.13.1] - 2026-05-26

### Fixed
- CLI verdict-print used `detail.conformant`; `ConformanceDetail`
  exposes `.ok`. Corrected, with a CLI regression test.

## [5.13.0] - 2026-05-26

### Added
- S97 standalone signed conformance certificate with Rekor v2 anchoring
  and an offline verifier.

<!-- __session95_release_v5_12_0_changelog__ -->
## [5.12.0] - 2026-05-25
### Added
- `nous dossier --anchor rekor_v2` and `nous dossier-spec --anchor rekor_v2` now expose the tile-backed
  Rekor v2 + RFC 3161 trusted-timestamp anchor on both CLI dossier
  paths. The `dossier-spec` (SKILL.md-directory) path gained the v2
  emit branch and verifier selection mirroring `dossier`, with a
  `_test_rekor_anchor_v2` hook for offline tests. Proven end-to-end:
  both paths emit a bundle whose `verify_offline.py` passes with
  VERDICT PASS against the live log (dossier log_index 4626112,
  dossier-spec log_index 4626706).
  <!-- __session95_dossier_spec_rekor_v2_changelog_v1__ -->

<!-- __session93_release_v5_11_0_changelog__ -->
## [5.11.0] - 2026-05-24

### Added

- Rekor v2 + RFC 3161 dossier emission (the v2 write path).
  `nous dossier --anchor rekor_v2` submits a manifest's canonical
  bytes to the tile-backed Sigstore Rekor v2 log (`log2025-1`),
  recovers the per-submission ephemeral ECDSA-P-256 leaf signature
  from the server-returned leaf body, requests an RFC 3161 trusted
  timestamp over that signature from the Sigstore TSA, and embeds
  both in the dossier's `transparency_log` block. The emitted
  `verify_offline.py` is the v2 variant assembled by
  `offline_verifier_builder` with the pinned production log-key
  allowlist; it checks the leaf-to-manifest ECDSA tie, the checkpoint
  Ed25519 signature, the RFC 6962 inclusion proof, and the RFC 3161
  trusted time, fully offline with only `cryptography` plus stdlib.
  Proven end-to-end against the live log (log_index 4598985).
  <!-- __session93_dossier_rekor_v2_emit_changelog_v1__ -->

### Fixed

- v2 emission attached the RFC 3161 token via `model_copy(update=...)`
  on the frozen `RekorAnchorV2`; on this model the updated value did
  not reach `model_dump()` / `to_manifest_block()`, so the emitted
  manifest carried no token and offline timestamp verification
  failed. Emission now re-constructs the anchor with every field plus
  the token, which serializes correctly.
  <!-- __session93_dossier_rekor_v2_token_changelog_v1__ -->

## [5.10.0] - 2026-05-23

### Added

- Rekor transparency-log API v2 verification support.
  `MAX_SUPPORTED_REKOR_API_VERSION` is now 2;
  `parse_manifest_json_with_anchor_v2` dispatches a manifest's
  `transparency_log` block by its `rekor_api_version` discriminator
  (absent or 1 -> the existing v1 SET-based path, byte-identical;
  2 -> the v2 checkpoint path; higher -> refused). The v1 read path is
  unchanged. v2 anchor emission is not part of this release.
  <!-- __session91_rekor_v2_dispatch_changelog_v1__ -->
- Portable offline verifier for v2-anchored dossiers:
  `offline_verifier_builder` assembles a standalone `verify_offline.py`
  (cryptography + stdlib only) from the shipped Rekor v2 read-path
  modules, guarded by an anti-drift equivalence test.
  <!-- __session90_offline_verifier_changelog_v1__ -->
- Pinned the production Sigstore Rekor v2 log key
  (`log2025-1.rekor.sigstore.dev`) into the verifier allowlist, proven
  against a real checkpoint and a synthetic full verify flow.
  <!-- __session90_rekor_v2_pin_changelog_v1__ -->
- Release pipeline phase-9 UX smoke now also runs `nous verify` from
  the clean install venv.
  <!-- __session90_phase9_verify_changelog_v1__ -->
- Differential test (`tests/test_runner_codegen_equiv.py`): asserts the
  AST runner and codegen derive an identical semantic surface (souls,
  messages, per-soul model/tier/senses/memory-field names, law
  constants) from each gate-clean source. The codegen side recovers the
  surface from the emitted module via stdlib `ast`, so a pass proves
  codegen emits what the runner consumes. Routes are deferred to a
  separate forward test. <!-- __session89_g1_changelog_v1__ -->

### Changed

### Fixed

- AST runner ignored declared per-cycle cost ceilings. `_extract_cost_ceiling`
  tested `isinstance(law, LawCost)` where `law` is a `LawNode` wrapper (payload
  in `.expr`), so the check was always false and the runner silently used the
  0.10 default. Now reads `law.expr` (matching codegen). Surfaced by the new
  differential test.

<!-- __session82_release_v5_5_0_changelog__ -->
<!-- __session86_release_v5_8_1_changelog__ -->
<!-- __session88_release_v5_9_0_changelog__ -->
## [5.9.0] - 2026-05-21

### Added
- Rekor v2 read-path verifier (modules only; not yet wired into the
  live verify flow -- dispatch lands in a later release). `rekor_entry`
  normalizes hashedrekord v0.0.1 and v0.0.2 leaf bodies into one value
  object (DER SubjectPublicKeyInfo public key, hex digest), recognizing
  and refusing dsse. `rekor_checkpoint` verifies a C2SP signed-note
  checkpoint (Ed25519 log signature, key ID per the signed-note spec)
  and an RFC 6962 inclusion proof, taking root hash and tree size from
  the verified checkpoint. `rekor_verify_v2` composes both with the
  Path-beta leaf-to-manifest ECDSA tie and reports four independent
  per-step results (leaf digest, leaf signature, checkpoint signature,
  inclusion proof) so an auditor sees exactly which link broke.
- `RekorAnchorV2` v2 anchor manifest schema with a `rekor_api_version`
  discriminator present only in v2 blocks. v1 anchor blocks omit it and
  the reader treats absence as v1, so every historical v1 dossier and
  its signature remain byte-identical.

### Changed
- PYTEST_FLOOR raised 596 -> 641.

## [5.8.1] - 2026-05-21

### Fixed
- The undefined-name gate is now enforced by `nous run` and hot-reload,
  not only `nous compile`. nous_ast_runner executes the AST live (no
  codegen), so `nous run` performs a throwaway codegen pass and refuses
  (CodegenSemanticError, exit 1) before any execution if a generated
  module would reference an undefined name. `run` and `compile` now
  reject the same sources by the same check.

<!-- __session86_release_v5_8_0_changelog__ -->
## [5.8.0] - 2026-05-21

### Added
- `rekor_signing_config` module: a Sigstore SigningConfig v0.2 loader
  and Rekor transparency-log endpoint selector. Makes the
  SigningConfig the single source of truth for which Rekor tlog
  endpoint to submit to, removing hardcoded URL/path assumptions
  (per the rekor-tiles client spec: the v2 URL MUST NOT be
  hardcoded). Selects the highest API version the client supports
  (currently v1), grouped by operator, honoring validFor windows.
  Fails closed with RekorApiVersionUnsupported if only a
  higher-than-supported API version is available, rather than
  silently downgrading. Submission and offline verification are
  unchanged; Rekor v2 submission/verification (tiles, inclusion
  proof, checkpoint) remain future work.

<!-- __session86_release_v5_7_1_changelog__ -->
## [5.7.1] - 2026-05-21

### Fixed
- Codegen now emits `HEARTBEAT_SECONDS` and `COST_CEILING`
  unconditionally (using defaults when no `world` block is present),
  so generated modules for world-less sources no longer reference
  these as undefined names. World-bearing output is byte-identical.
  Caught by the S85 undefined-name gate.

<!-- __session85_release_v5_7_0_changelog__ -->
## [5.7.0] - 2026-05-21

### Added
- `null` / `none` as a first-class literal mapping to Python `None`;
  `== null` / `!= null` emit `is None` / `is not None`.
- `guard <expr> else <action>` now honored: the else action (any
  statement) is emitted before the guard return instead of being
  silently dropped.
- Codegen-time undefined-name gate: `nous compile` runs pyflakes as a
  library over generated Python and REFUSES with `CodegenSemanticError`
  if any name is undefined, before writing output. Ignores unused
  imports and all non-undefined-name categories.

### Changed
- `customer_service` template binds `message` in soul Triage from a
  `superbrain_search` sense call (was unbound).
- Regression baseline re-anchored to gate-verified codegen output for
  the 7 templates whose output changed under the null / guard-else fixes.

### Fixed
- Release pipeline phase 10 is idempotent on duplicate upload
  (`twine upload --skip-existing`; duplicate-400 no longer aborts
  before tag).

<!-- __session84_release_v5_6_0_changelog__ -->
## [5.6.0] - 2026-05-20

### Added

- **Rekor v2 migration P1: trust root mirror (S84 #3a/#3b).** New
  `infra/sigstore/signing_config.json`, a pinned snapshot of the
  Sigstore SigningConfig resolved via TUF on 2026-05-20 (v1-only:
  the production config lists only `rekor.sigstore.dev` at
  `majorApiVersion: 1`, by Sigstore's stated decision to withhold the
  Rekor v2 URL from TUF until clients upgrade). New
  `scripts/refresh_signing_config.py`: a stdlib-only refresh that drives
  a version-pinned `sigstore` CLI (`sigstore plumbing update-trust-root`)
  via subprocess and never imports `sigstore` into the NOUS runtime,
  writing the resolved config to a staging path. A monthly systemd timer
  (`infra/systemd/sigstore-signing-config-refresh.{service,timer}`) runs
  the refresh as an unprivileged `nous-refresh` user under a hardened
  sandbox; promotion of a changed config into the repo is a deliberate
  commit.
- **6 new tests** in `tests/test_signing_config_mirror.py` validating the
  pinned mirror offline (mediaType, rekorTlogUrls shape, v1 presence).
  PYTEST_FLOOR raised 560 -> 566.

### Notes

- No runtime code path consumes the mirror yet; `rekor_anchor.py` is
  unchanged. P1 is the trust-root plumbing for the v2 read path (P2,
  planned v5.7.0). The dependency surface of `nous-lang` is unchanged:
  the `sigstore` tool lives in an isolated venv, not in the wheel.
- The homepage story timeline was rebuilt into ascending order with
  v4.14.0 through v5.5.0 cards (web-only, not in this package).
- `CHANGELOG.md` was folded to ASCII for typographic characters; the
  `POLICY.2` Greek grammar-keyword reference is retained intentionally.

## [5.5.0] - 2026-05-17

### Added

- V2 response shape for `POST /v1/verify-dossier` (S82 #1b): backward-compatible opt-in via new `policy` request field. When `policy` is present, returns `spec_version: "verify-dossier/v2"`, `verdict` (ACCEPT/REJECT), `trust_level` (rekor_anchored / ed25519_only / none), `policy_applied`, `checks{8}` (each with discriminated `ok: true | false | "skipped_unanchored" | "skipped_no_policy"` plus `errors[]`), `evidence`, and `human_readable{verdict_summary, trust_explanation, next_steps[]}`. When `policy` is omitted the legacy V1 response shape is preserved byte-identically for existing clients.
- `dossier.VERIFY_OFFLINE_PY_HYBRID` (S82 #1a): hybrid offline verifier that accepts both Rekor-anchored and unanchored dossiers. Strict by default; new `--allow-unanchored` flag explicitly opts into unanchored verification. Replaces `VERIFY_OFFLINE_PY_WITH_REKOR` as the verifier source shipped from `nous-lang.org/verify_offline.py`.
- Six new `tests/test_dossier_hybrid_template.py` cases covering the unanchored verification path of the HYBRID template.
- Twelve new `tests/test_verify_dossier_endpoint_v2.py` cases covering V2 endpoint dispatch, verdict computation, policy defaults, check skipping, evidence assembly, and error propagation.

### Changed

- `nous-lang.org/verify.html` JS refactored for V2 response shape (S82 #1c): verdict banner, four status pills (SIGNATURE, SOURCE ID, ANCHORED, REKOR ANCHOR with composite state), evidence block with clickable Rekor log link, collapsible trust explanation, next-steps list, and per-check diagnostics. POST body opts into V2 with a permissive policy (`require_anchor: false`) so unanchored dossiers render with honest evidence rather than a hard REJECT. Wording in path-card #2 and the Run-offline note updated to reflect HYBRID-mode verifier.
- `nous-lang.org/ide.html` Dossier tab (S82 #1c2): same V2 surface as verify.html, adapted to IDE element IDs (`dossier-*`) and the compact tab layout.
- `nous-lang.org/verify_offline.py` (S82 #1c): re-extracted from `dossier.VERIFY_OFFLINE_PY_HYBRID`. SHA-pinned at deploy time.
- `PYTEST_FLOOR` raised 542 -> 560 to reflect the new tests (S82 #1d).

<!-- __session81_release_v5_4_0_changelog__ -->
## [5.4.0] - 2026-05-17

### Added

- Public `POST /v1/verify-dossier` endpoint (S81 #1): unauthenticated, rate-limited 30/minute, accepts a `manifest_json` string, returns structured `signature_ok`, `rekor_set_ok`, `rekor_inclusion_ok`, `manifest_sha256`, `rekor_log_index`, `rekor_integrated_at`, and `errors[]`. Convenience surface for browser verification; offline `verify_offline.py` remains the canonical trust path.
- `rekor_anchor.RekorVerifyDetail` Pydantic V2 strict frozen model with granular `pubkey_in_allowlist`, `set_signature_ok`, `inclusion_body_ok` booleans plus `errors[]` (S81 #1).
- `rekor_anchor.verify_rekor_anchor_offline_detail()` (S81 #1): no-early-exit variant that evaluates each check independently for diagnostic visibility.
- IDE: new `Dossier` tab (S81 #2) calling `/api/v1/verify-dossier` with drag-drop `manifest.json` / `skill_export.zip` support via JSZip 3.10.1 (SRI-pinned). Tab sits between `Verify` (source) and `Graph` for semantic grouping of verification flows.
- `nous-lang.org/verify.html` (S81 #3): standalone verification surface with the same drag-drop component, three trust paths documented (browser, offline, CLI), and links to Sigstore Rekor for anchored entries.
- `nous-lang.org/verify_offline.py` (S81 #3): byte-identical static extraction of `dossier.VERIFY_OFFLINE_PY_WITH_REKOR`. Auto-synced by the S81 #3 patcher; sha256 verified against the live source of truth on every apply.

### Changed

- `rekor_anchor.verify_rekor_anchor_offline()` refactored to delegate to `verify_rekor_anchor_offline_detail()`; outcome byte-equivalent to S80, asserted across all three captured fixtures by `tests/test_rekor_anchor.py::TestVerifyRekorAnchorOfflineDetail::test_legacy_bool_matches_and_of_detail_fields`.
- `PYTEST_FLOOR` raised 530 -> 542 (9 new endpoint tests + 3 new rekor detail tests, all shipped in S81 #1).

<!-- __session80_release_v5_3_0_changelog__ -->  <!-- __nous_aetherproof_release_530_docs_v1__ -->
## [5.3.0] - 2026-05-16

### Added

- **Rekor anchoring (Path-beta dual signing).** Optional `--anchor rekor` flag on `nous dossier-spec` and `nous skill-export` (and the corresponding HTTP endpoints) anchors emitted manifests into the public Sigstore Rekor transparency log. New module `rekor_anchor.py`. The Rekor leaf carries a per-submission ephemeral ECDSA-P-256 signature over the manifest's canonical body bytes; the existing Ed25519 manifest signature is preserved unchanged. Both signatures cover the same bytes; the dual-signing design works around the incompatibility between Ed25519 and Rekor's `hashedrekord/0.0.1` leaf format (Sigstore issue #851).
- **Self-contained offline verifier.** Dossiers emitted with `--anchor rekor` ship a `verify_offline.py` that validates the Ed25519 manifest signature, the source SHA-256, the Rekor SignedEntryTimestamp, AND the ECDSA-P-256 leaf signature against canonical body bytes -- all offline, no network calls, no NOUS install needed (only `cryptography>=42`). Pinned Sigstore Rekor public key allowlist shipped in the verifier.
- **27 new tests** in `tests/test_rekor_anchor.py` covering the Pydantic V2 model, failure modes (RekorUnavailable, RekorRejected), offline verify (positive + 6 rejection axes), raw-b64 Ed25519 PEM helper, post-Path-beta wire shape, and the `/v1/skill/export` `anchor` field. PYTEST_FLOOR raised 503 -> 530.
- **Live Rekor anchor fixture.** `tests/rekor_fixtures/valid_anchor.json` is the wire response from the first NOUS payload submitted to public Rekor (log_index 1554376230, integrated 2026-05-16T20:08:25Z UTC). Used as the offline-verify positive-case fixture. Anyone can retrieve the live entry: `curl https://rekor.sigstore.dev/api/v1/log/entries?logIndex=1554376230`.
- **`docs/REKOR_ANCHOR.md`**: full reference covering the Path-beta architecture, Sigstore issue #851 explanation, wire format, offline-verify procedure, byte-identity guarantee for `anchor=none`, Sigstore key rotation policy.

### Changed

- `pyproject.toml` py-modules list extended with `rekor_anchor`.
- Wheel content gate (`scripts/release.py`) now requires `rekor_anchor.py` in addition to the v5.2.0 set; PYTEST_FLOOR raised 503 -> 530.
- `dossier.py::VERIFY_OFFLINE_PY_WITH_REKOR` embedded verifier rewritten to match Path-beta semantics: ECDSA-P-256 verify of leaf signature over canonical body bytes, replacing the prior byte-identity check that assumed Ed25519 direct submission.

### Notes

- **Byte-identity guarantee preserved**: without the explicit `--anchor rekor` opt-in, manifests are byte-identical to v5.2.0 output. Existing customers see no change.
- **Air-gapped operation**: `--anchor rekor` fails hard on Rekor unreachability rather than falling back silently. Customers in air-gapped environments should omit the flag; the v5.2.0-equivalent dossier remains Article 14-compliant for inner-circle audit.
- The per-submission ECDSA-P-256 keypair is ephemeral: generated at submission time, used once, discarded. Customers do not manage Rekor-side key material.

<!-- __session77_release_v5_2_0_changelog__ -->
## [5.2.0] - 2026-05-16

### Added

- **`nous skill-export` subcommand.** Inverse of `nous dossier-spec`: emit an agentskills.io-compliant skill (SKILL.md + nous.yaml) from a NOUS `.nous` program. New helper module `skill_export.py`, new CLI wrapper `cli_skill_export.py`.
- **`POST /v1/skill/export` HTTP endpoint.** Streams an `application/zip` containing the emitted skill plus, by default, a fully-signed Annex IV dossier under an ephemeral Ed25519 key. Rate-limited 10/minute per API key. Timeout 60s. Header `X-Skill-Name` carries the resolved skill name.
- **IDE Export Skill button.** New toolbar button in the NOUS IDE (`/ide.html`) next to Download .py. Prompts for description and (optional) skill name, POSTs to `/v1/skill/export`, downloads the resulting ZIP. API key stored in `localStorage` after first use, matching the existing saveTemplate convention.
- **62 new tests** covering schema (40), CLI surface (11), and HTTP endpoint (11) including end-to-end ZIP -> `verify_offline.py` -> VERDICT: PASS. PYTEST_FLOOR raised 441 -> 503.
- **`docs/SKILL_EXPORT.md`**: full reference covering translation surface, all three call sites (CLI, API, IDE), output bundle layout, determinism boundary, refusal conditions, and the chain of custody.

### Changed

- `pyproject.toml` py-modules list extended with `skill_export`, `cli_skill_export`.
- Wheel content gate (`scripts/release.py`) now requires the 2 new modules in addition to the v5.1.0 set.
- `/v1/health` reports `cli_commands: 44` (was 43).

### Notes

- Skill export translation is **lossy and one-way**: NOUS constructs the agentskills.io schema cannot hold (instincts, mitosis, immune, nervous-system topology, message contracts) are dropped. The original `.nous` program retains them at runtime.
- The API and IDE surfaces use **ephemeral Ed25519 keys per request**. For stable signing keys across many exports, use the CLI surface plus `nous dossier-spec --key PATH` on the emitted skill directory.
- The `.nous` world-level `cost_cap: X CCY` shorthand (distinct from `law cost_<name> = $... per cycle`) is not recognized by the exporter; planned for a future minor.

<!-- __session77_release_v5_1_0_changelog__ -->
## [5.1.0] - 2026-05-16

### Added

- **`nous dossier-spec` subcommand.** Emit EU AI Act Annex IV-aligned, Ed25519-signed compliance dossiers directly from agentskills.io-compliant skill folders. New helper module `dossier_spec.py`, new CLI wrapper `cli_dossier_spec.py`.
- **`skill_md.py` sidecar format.** Pydantic V2 schema (`NousSidecar`, `NousToolSpec`, `MoneyAmount`, `SkillMDFrontmatter`), parser (`parse_skill_dir`, `parse_skill_md_file`, `parse_sidecar_file`), and translator (`translate_to_program`) for `SKILL.md` + adjacent `nous.yaml`.
- **Deterministic source envelope** (`source.nous` in skill_md dossiers): canonical byte sequence wrapping `SKILL.md` and `nous.yaml` whose SHA-256 anchors the manifest.
- **`--key PATH` CLI flag** on `nous dossier-spec` for CI/CD-friendly Ed25519 signing key override (fallback to `manifest.default_key_path()` with auto-create).
- **44 new tests** covering schema, parser, translator, CLI end-to-end, and `nous dossier` regression. PYTEST_FLOOR raised 397 -> 441.
- **6 new test fixtures** under `tests/skill_md_fixtures/`: minimal, basic, extended, invalid-currency, over-budget, missing-nous-block.
- **`docs/SKILL_MD_SIDECAR.md`**: schema reference, CLI flag documentation, envelope format spec.

### Changed

- `skill_md.translate_to_program` now sets `world.max_ticks = sum(tool.max_calls)` so emitted programs are immediately SMT-verifiable without further user input.
- `pyproject.toml` py-modules list extended with `skill_md`, `dossier_spec`, `cli_dossier_spec`.
- Wheel content gate (`scripts/release.py`) now requires the 3 new modules in addition to the existing `_version.py`, `nous.lark`, `grammar_data.py`.

### Notes

- `dossier-spec` translator currently narrows currency to USD and EUR; sidecar parses any ISO 4217 shape, broader currency support tracked for a future minor.
- Manifest schema unchanged; `source_kind: Literal["nous","skill_md"]` discriminator deferred to v5.2.0.
- Envelope format is v1; future widenings will increment while keeping `verify_offline.py` format-agnostic.

## [5.0.0] - 2026-05-03

### Breaking

- **Pricing schema v1.0 -> v2.0 field rename.** The `*_usd` suffix
  has been dropped from `PricingEntry` to make per-token rates
  currency-agnostic; per-table `_currency` is now authoritative.
    - `input_per_1m_usd`            -> `input_per_1m`
    - `output_per_1m_usd`           -> `output_per_1m`
    - `input_cached_per_1m_usd`     -> `input_cached_per_1m`
    - `input_cache_write_per_1m_usd`-> `input_cache_write_per_1m`
    - `hourly_cost_usd`             -> `hourly_cost`
  Existing v1.0 pricing TOMLs continue to load via a loader-side
  backward-compat translator that emits exactly one
  `DeprecationWarning` per file. Run `nous prices upgrade <file>`
  to migrate.

- **`PricingTable.sha256()` canonical form changed for v1.0 inputs
  after migration.** The pre-translation v1.0 hash and the
  post-Phase-5b hash for the same logical data will differ
  because canonical field names changed. No production dossiers
  existed prior to this release, so the break has zero deployed
  impact. Going forward, sha256 is stable across v1->v2 loads
  because the translator runs before canonicalisation.

### Added

- **`nous prices upgrade <input.toml> -o <output.toml>`** -- new
  CLI subcommand. Line-based migration that preserves comments,
  blank lines, and formatting verbatim. Validates the migrated
  TOML through the v2 loader and full Pydantic validation BEFORE
  writing the output file. Idempotent on v2.0 input. Refuses to
  overwrite output without `--force`. Supports `--in-place`.

- **EUR end-to-end SMT cost verification.** Programs declaring
  `cost_cap: <amount> EUR` and using a pricing table with
  `_currency = "EUR"` now compile cleanly under `--smt`. Z3
  round-trip confirmed: provable obligations return UNSAT,
  refuted obligations return SAT with counterexamples. The
  Phase 5a `_validate_currency_consistency` guard remains:
  mixing pricing-currency and cap-currency inside a single
  proof is still refused (FX rates are not auditable).

- **`pricing/eur_example.toml`** -- shipped EUR-native pricing
  demonstration with three Mistral models and a local-ollama-eur
  entry. Values are illustrative; production use requires
  provider verification.

- **`tests/test_pricing_v1_compat.py`** (12 tests) locking in
  the v1->v2 loader translator: DeprecationWarning emission,
  sha-stable v1==v2 invariant, dual-name rejection, decimal
  precision preservation.

- **`tests/test_cli_prices_upgrade.py`** (18 tests) covering
  every upgrade CLI behaviour including comment / blank-line
  preservation and post-migration Pydantic validation.

- **`tests/test_smt_emit_eur.py`** (11 tests) end-to-end EUR
  cost verification including Z3 round-trip with provable and
  refuted obligations at multiple `max_ticks` scales.

### Removed

- The v4.13.0 USD-only escape hatch in
  `smt_emit.py::_validate_world` (the `if w.cost_cap.currency
  != "USD"` block raising "USD only"). Phase 5a's
  `_validate_currency_consistency` remains in place as the
  asfaleia floor for mismatched-currency cases.

- `tests/test_smt_emit.py::test_eur_currency_rejected_v4_13`.
  The test asserted error message "USD only" which no longer
  exists. The mismatch case it exercised (USD pricing + EUR
  cap) is covered by `test_currency_consistency_eur_pricing_rejects`
  and the new `test_smt_emit_eur.py::TestCurrencyMismatchStillRejected`
  class.

### Migration guide

```bash
# Migrate a v1.0 pricing TOML in place:
nous prices upgrade ./nous_prices.toml --in-place

# Migrate to a separate output file (safe for review):
nous prices upgrade ./nous_prices.toml -o ./nous_prices_v2.toml
diff ./nous_prices.toml ./nous_prices_v2.toml

# After migration, cost_cap.currency MUST equal pricing _currency.
# If your project uses a non-USD provider (e.g. Mistral via Le
# Plateforme), update BOTH sides:
#   1. _currency = "EUR"        in your pricing TOML
#   2. cost_cap: 0.50 EUR       in your world block
```

PYTEST_FLOOR: 354 -> 394

## [4.18.0] - 2026-05-01

### Added
- `DiffSide` provenance model in `nous_api.py`: classifies one side of a diff
  comparison by `kind` (template / editor / paste / replay / file / unknown),
  optional `identifier`, and optional `label` override.
- `DiffRequest.original_side` and `DiffRequest.modified_side` (both optional;
  default `None` = backward compatible with 4.16.x clients).
- `render_diff_side()` canonical renderer producing deterministic display
  strings: `Template: sycophancy_guard`, `Editor (current)`, `Paste A`,
  `Replay 550e8400...`, `File: sample.jsonl`, `(unknown source)`.
- `/v1/diff` response now includes `original_label` and `modified_label`
  fields, server-rendered via the canonical function. Clients that send
  no provenance get `(unknown source)` for both -- explicit, not fabricated.
- 17 regression tests in `tests/test_diff_side.py` covering every kind,
  edge cases (anonymous paste, missing identifier, label override),
  request roundtrip, and Literal enum rejection of unknown kinds.

### Fixed
- The IDE diff card no longer needs to hardcode the literal
  `original.nous -> modified.nous` string. All four flows (Save bar,
  template-vs-editor, paste-vs-paste, replay-vs-replay) now have a
  contract-defined provenance shape they can fill in. Frontend wiring
  follows in a separate commit (lives outside this repo at /var/www/).

### Architectural notes
- Mirrors W3C PROV: every comparison artifact has TWO sides, each with
  identity + origin metadata. Removes the audit-trail liability where
  `nous dossier` evidence pointed at fictional file names.
- `kind` is a closed Literal enum. New kinds are explicit additions, not
  silent string drift. `unknown` is the safe default; clients are not
  forced to lie.
- Server computes labels once. Audit logs and dossiers see stable strings
  regardless of client UI version.

### Breaking
- None. Existing 4.16.x clients sending only `original` and `modified`
  continue to work; the response gains two new fields they can ignore.

PYTEST_FLOOR: 320 -> 337

## [4.17.0] - 2026-05-01

### Added
- `ast_nodes.iter_route_edges(nervous_system)`: canonical iterator yielding
  `(source, target, kind)` tuples over every NerveStatement edge
  (RouteNode, MatchRouteNode, FanInNode, FanOutNode, FeedbackNode).
  Single source of truth for route enumeration; reimplementing this
  dispatch elsewhere is now a regression.
- 10 regression tests in `tests/test_iter_route_edges.py` covering
  every variant, silence-arm filtering, empty/None inputs, and
  unknown-subtype panic. PYTEST_FLOOR raised 310 -> 320.

### Fixed
- `nous show` no longer silently drops FanIn/FanOut/Feedback edges.
  Previously the `hasattr(r, "source") and hasattr(r, "target")` guard
  matched only RouteNode; programs with multi-source/multi-target
  topology displayed wrong edge counts.
- `nous cost-cap` no longer crashes on programs containing FanOutNode
  or FeedbackNode. Previously `route.target` access raised AttributeError
  on these variants.
- `behavioral_diff._get_routes` now delegates to `iter_route_edges`,
  collapsing 27 lines of duplicated dispatch into 4. Behavior preserved
  by existing test suite.

### Dependencies
- `cryptography>=42,<47` promoted from `[smt]` extra to a base dependency.
  `cli.py` loads `cli_dossier` -> `dossier` at module import (Session 64),
  so cryptography was already a hard requirement for any working install.
  The `[smt]` extra now contains only `z3-solver`.

### Internal
- NerveStatement dispatch sweep, phase 1-4. Remaining inline dispatch
  in `verifier.py`, `validator.py`, `codegen.py` deliberately retained:
  those sites do per-kind work beyond edge enumeration and need separate
  refactors.

<!-- __session63_changelog_v4_13_0__ -->

<!-- __session63_changelog_v4_13_1__ -->
<!-- __session64_changelog_v4_13_2__ -->
<!-- __session64_changelog_v4_13_3__ -->
<!-- __session65_changelog_v4_16_0__ -->
<!-- __session66_changelog_v4_16_1__ -->
## [4.16.1] - 2026-04-30
### Fixed
- **`/v1/diff`** crashed with `'FeedbackNode' object has no attribute
  'source'` (and `.target`) when either input contained a
  `FeedbackNode`, `FanInNode`, `FanOutNode`, or `MatchRouteNode` in
  its `nervous_system`. Three call sites had blind
  `route.source` / `route.target` access:
    1. `behavioral_diff._get_routes`
    2. `behavioral_diff._get_entrypoints`
    3. nested `_get_routes` inside
       `nous_api_server._transform_diff_for_ide`.
  All three now isinstance-dispatch over every `NerveStatement`
  variant and emit the correct edges (or "is a target" set).
### Tests
- New `tests/test_behavioral_diff_routes.py` (+8 tests) locks in the
  dispatch behavior for each NerveStatement variant plus mixed and
  empty cases. Pytest floor: 302 -> 310.
## [4.16.0] - 2026-04-30
### Added
- **`PUT /v1/templates/{name}`** --- save a `.nous` world template
  to `TEMPLATES_DIR`. Pairs with the existing
  `GET /v1/templates/{name}` (read) for full RESTful CRUD on
  templates. Pipeline:
  1. Hard auth (`require_write_api_key`): empty `API_KEYS` -> 403,
     missing or invalid key -> 401. Reads remain soft-auth.
  2. Name sanitisation: `^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$`,
     resolved path must stay inside `TEMPLATES_DIR`.
  3. Lint gate: `governance_lint` errors block the save unless
     `force=true`. Linter crash treated as has_errors.
  4. Backup: existing file copied to
     `<name>.nous.bak.<YYYYmmddTHHMMSS_uuuuuu>`, oldest pruned
     beyond 5 backups.
  5. Atomic write: `tempfile -> fsync -> os.replace`. No reader
     ever sees a partial file.
  6. Response includes `sha256` of bytes written.

### Architectural notes
- **No alias endpoints added.** The Session 64 sec.6.3 plan listed
  `/v1/policies/list` and `/v1/policies/validate`, but the
  existing `GET /v1/governance/policies` and
  `POST /v1/governance/lint` already cover those. Aliasing
  doubles the API surface for zero new capability and was
  rejected.
- **Endpoint named for what it actually does.** A `.nous` template
  contains the entire world (souls, mind, governance), not just
  policies. `templates/save` is honest naming.

### Tests
- `tests/test_templates_save.py` --- 13 new tests covering hard
  auth (3 paths), happy path, backup creation + pruning to 5,
  lint-errors-blocks-save, force-override, lint-unavailable,
  lint-crash, and three name-safety rejections.
- PYTEST_FLOOR: 289 -> 302.

### Compatibility
- No changes to existing endpoints. No grammar / AST / codegen
  changes. 57/57 regression templates baseline-stable.

<!-- __session65_changelog_v4_15_0__ -->
## [4.15.0] - 2026-04-30
### Added
- **`GET /v1/replay/list`** --- enumerate replay logs in
  `NOUS_REPLAY_DIR` (default `/var/lib/nous/replays`,
  env-overridable). Returns per-log metadata (name, size,
  mtime, last_seq_id, last_hash, last_kind) via O(8KB) tail
  read. Does not validate hash chains; pair with
  `/v1/replay/verify` for integrity.
- **`POST /v1/replay/diff`** --- lockstep compare two replay
  logs by `(seq_id, hash)`. Body: `{a, b, max_events?}`
  (filenames inside `NOUS_REPLAY_DIR`). Returns status =
  `identical | divergent | truncated_a | truncated_b | error`,
  with first divergence event side-by-side.

### Security
- New endpoints sandbox filenames to `NOUS_REPLAY_DIR`. Reject
  path separators, leading dot, parent-dir traversal, and
  symlinks pointing outside the directory. Existing replay
  endpoints (`summary`, `events`, `verify`) preserve their
  current absolute-path behaviour for backward compatibility.

### Tests
- `tests/test_replay_list_diff.py` --- 11 new tests covering
  list metadata, list filtering, diff identical / truncated_a /
  truncated_b / divergent, and four path-safety rejections.
- PYTEST_FLOOR: 278 -> 289.

### Compatibility
- No changes to existing endpoints. No grammar / AST / codegen
  changes. 57/57 regression templates baseline-stable.

<!-- __session64_changelog_v4_14_0__ -->
## [4.14.0] - 2026-04-29

### Added

- **`nous dossier <source.nous>`** --- new top-level subcommand
  for EU AI Act Annex IV compliance bundles. Takes a NOUS source
  plus its signed manifest, validates the full crypto chain, and
  emits a self-contained directory:

  ```
  source_dossier_<timestamp>/
      source.nous           audited program
      manifest.json         signed manifest (copy)
      pricing.toml          active pricing layer snapshot
      public_key.b64        raw 32-byte Ed25519 pubkey
      README.md             Annex IV item-by-item mapping
      verify_offline.py     portable verifier (cryptography only)
  ```

  Pre-conditions verified before any file is written
  (raises `DossierError` otherwise):
  1. Manifest Ed25519 signature is valid.
  2. Source bytes hash matches `manifest.source_sha256`.
  3. Active pricing TOML hash matches `manifest.pricing_sha256`.
  4. Re-emitted SMT spec hash matches `manifest.smt_spec_sha256`.

- **`verify_offline.py`** ships in every dossier. Pure stdlib +
  `cryptography` library. No NOUS install required. Re-checks
  Ed25519 signature and source SHA-256, prints PASS/FAIL with
  exit `0` / `1`. Designed for regulators and auditors who hold
  the dossier directory and the publisher's public key.

- New module `dossier.py` (`build_dossier()`, `DossierError`,
  `DossierResult`).
- New CLI module `cli_dossier.py` (`cmd_dossier`,
  `build_dossier_parser`).

### Architectural decision

- The original Session 63 candidate name was
  `nous prices export --format=annex_iv`. Renamed to top-level
  `nous dossier` because a dossier composes manifest + source +
  pricing + crypto, not pricing alone. The `nous prices` tree
  stays focused on pricing operations (`show`, `init`, `verify`,
  `age`).

### Tests

- `tests/test_dossier.py` --- 6 tests (272 -> 278 total).
  - happy path emits 6 expected files
  - README contains Annex IV mapping items 1-9
  - verify_offline.py is executable
  - tampered source -> source.sha256 mismatch
  - tampered manifest -> Ed25519 signature does NOT verify
  - non-empty output dir -> refuse to overwrite

### Packaging

- Added `dossier` and `cli_dossier` to `pyproject.toml` py-modules
  so wheel installs include both.

## [4.13.3] - 2026-04-29

### Added

- **`--smt-margin PCT` flag** for `nous verify --smt`. Proves
  `total_cost <= declared_cap * (100 - PCT) / 100` instead of
  `total_cost <= declared_cap`. Conservative buffer for compliance
  use cases (e.g. EU AI Act dossiers where regulators expect a
  proven safety margin against billing surprises). Range `0..99`.
  Default `0`. Example:
  ```
  nous verify file.nous --smt --smt-margin 20
  PROVEN: total_cost <= $0.4 USD across all execution paths.
    Declared cap: $0.5 USD, safety margin: 20%.
  ```

- New `SMTSpec.cost_cap_margin_pct: int` field (default `0`).
- New `Manifest.safety_margin_pct: Optional[int]` field. Populated
  only when `--smt-margin > 0`; absent from canonical JSON when
  margin is zero (preserves manifest schema for non-margin runs).

### Backward compatibility

- `--smt-margin 0` (default) preserves the v4.13.2 obligation
  literal and SMT-LIB serialize structure exactly. The spec sha256
  cycles on the version-string bump (the `NV:` canonical key
  includes `nous_version`), as it does on every release.
- 57 / 57 regression templates baseline-stable.
- All cost_cap demo templates compile, verify, and emit manifests
  byte-identically when `--smt-margin` is omitted.

### Tests

- `tests/test_smt_margin.py` -- 8 new tests (264 -> 272 total).

## [4.13.2] - 2026-04-29

### Removed

- **Broken AetherProof publish path.** `manifest.publish_to_aetherproof()`,
  the `AETHERPROOF_DEFAULT_URL` constant, and the `--publish` /
  `--publish-endpoint` CLI flags on `nous verify --smt` are gone.
  The shipped client posted to `https://api.aetherlang.online/v1/manifests`,
  but that POST endpoint was never built (only `GET /v1/manifests/{id}`
  exists publicly), and the payload schema NOUS sent did not match what
  the AetherProof service expects (gate evidence, not pre-signed
  manifests). Calling `--publish` on v4.13.1 always failed with
  `HTTP 404`.

### Architectural decision

- **NOUS manifests are self-verifying offline artifacts.** A holder of
  the manifest file plus the publisher's Ed25519 public key can verify
  authenticity without contacting any service. Storage is the
  publisher's choice (filesystem, S3, IPFS, git release, etc.) -- no
  central-ledger dependency. `manifest.verify_manifest_signature()`
  remains the offline-verification primitive. `sign_manifest`,
  `manifest_json`, `parse_manifest_json`, and the keypair management
  helpers are unchanged.

### Documentation

- `docs/COST_VERIFICATION_GUIDE.md`, `docs/SMT_VERIFICATION_DESIGN.md`,
  and `docs/EU_AI_ACT_COMPLIANCE.md` updated to describe
  storage-agnostic, offline-verifiable manifests instead of
  POST-to-central-service.


## [4.13.1] - 2026-04-28

### Fixed

- **Shipped `pricing/defaults.toml` not found by wheel installs.**
  `pricing.py` hardcoded `<package>/pricing/defaults.toml`, but
  setuptools `data-files` installs the file at
  `<sys.prefix>/pricing/defaults.toml`. Fresh installs of v4.13.0
  could not run `nous verify --smt` (loader raised
  `FileNotFoundError: no pricing TOML found in any layer`).

  The package-defaults layer (layer 4) now resolves through a
  small helper that tries, in order:
  1. `<__file__>/pricing/defaults.toml` (dev tree, editable install).
  2. `<sys.prefix>/pricing/defaults.toml` (data-files install).
  3. `<sys.prefix>/share/pricing/defaults.toml` (some venv layouts).

  Layer index unchanged: still `4` (so existing tests and
  manifest provenance audits remain stable).

### Notes

- v4.13.0 was tagged and a GitHub release was published, but the
  wheel was **never uploaded to PyPI** because clean-install
  verification caught this issue first. v4.13.1 is the first
  v4.13.x to reach PyPI.



## [4.13.0] - 2026-04-28

### Added -- Formal SMT cost-bound verification

- **`cost_cap` world-body declaration** -- `cost_cap: 0.50 USD` declares a
  hard upper bound on total program spend. Currency parser supports USD
  (extensible to EUR etc. in Phase 5).
- **`max_ticks` world-body declaration** -- `max_ticks: 5` bounds the number
  of execution cycles. Required input for SMT proof.
- **Per-soul `tokens` declaration** -- `tokens: input=500 output=200`
  declares per-tick token estimates. Multiplied by per-token rates from
  the active pricing table to compute worst-case spend.
- **Layered pricing infrastructure** (`pricing/defaults.toml`):
  - Strict Pydantic loader with schema v1.0.
  - Priority order: `--prices` flag > `./nous.prices.toml` >
    `~/.config/nous/prices.toml` > package defaults.
  - Deterministic ordering, SHA-256 audit hash.
  - New CLI: `nous prices show / init / verify / age`.
- **`smt_emit.py`** -- deterministic SMT-LIB 2.6 emitter. Decimal -> exact
  rationals; no float artefacts. Output is byte-deterministic across
  runs and machines. New CLI: `nous emit-smt FILE.nous`.
- **`smt_verify.py`** -- Z3 wrapper with counterexample extraction and
  **constructive fix suggestions** (raise cap to X / reduce ticks to Y /
  identify largest contributor).
- **`manifest.py`** -- ed25519-signed JSON manifests (Sigstore/SLSA
  convention). Single self-contained file with embedded base64 signature.
  Tamper detection. AetherProof publish opt-in via `--publish`.
- **`nous verify FILE.nous --smt`** -- flagship CLI: parse -> emit -> solve
  -> manifest. Backward compat preserved: `nous verify FILE.nous` (no
  `--smt`) still runs governance lint as a build gate.
- **ed25519 key management** -- auto-generated at
  `~/.local/share/nous/keys/signing.key` (XDG, mode 0600).
  `--key-path` override supported.
- **`[smt]` optional extra** in `pyproject.toml`:
  `z3-solver>=4.15.0,<4.17.0` and `cryptography>=42,<47`.
- **Documentation**: `docs/COST_VERIFICATION_GUIDE.md`,
  `docs/SMT_VERIFICATION_DESIGN.md`, `docs/EU_AI_ACT_COMPLIANCE.md`.

### Changed

- Existing `nous verify` subparser extended with `--smt` flag. No new
  subparser registered. Default behaviour (no `--smt`) unchanged.

### Stats

- Tests: 184 -> 264 (+80).
- Regression templates: 54/54 byte-identical (additive arc only).
- Codegen touch: zero.
- New modules: `smt_emit`, `cli_emit_smt`, `smt_verify`, `manifest`,
  `cli_verify`, `pricing/*`.

---

## [4.12.0] - 2026-04-27

### Added

- **Single-source `VERSION` constant** -- `_version.py` is now the sole
  source of truth (`__version__: str` + `__version_tuple__: tuple`).
  `nous_api.py` reads it dynamically; no hardcoded version strings
  anywhere else.
- **R18 version-consistency test** -- verifies pip metadata matches
  `_version.__version__` after install. Run with
  `pip install -e .` to refresh metadata before invoking.
- **Atomic release pipeline** -- Phase 4.5 pyflakes gate added; release
  pipeline now has 10 phases, each commit-atomic.

### Fixed

- `cli.py`: missing `Any` in typing import.
- `nous_api_server.py`: `NousProgram` forward ref + `body`/`message`
  `NameError` in compile/verify/chat pipelines.
- `tests/conftest.py`: exclude `test_replay_phase_d.py` from collection
  (path-collection edge case).

### Changed

- Build artifacts (`build/`, `dist/`, `*.egg-info/`) added to
  `.gitignore`.

---

## [4.11.3] - 2026-04-25

### Fixed

- **Broken-template hotfix** -- `nous templates copy` was emitting a
  template that failed parser load on fresh installs.
- **Grammar single-source** -- `nous.lark` is now resolved through one
  canonical loader path. Previous duplicate-resolution paths (package
  vs sys.path) caused divergent parser state on certain installs.

---

## [4.11.2] - 2026-04-21

### Added

- **Templates as proper package** -- bundled `.nous` templates moved into
  the top-level `templates/` package and shipped via `package-data`.
  Reachable via `importlib.resources`.
- **`nous templates list / copy <name>`** CLI commands.

---

## [4.11.1] - 2026-04-21

### Changed

- **`nous_api.py` split** into thin importable library + dedicated
  `nous_api_server.py` runner. Programs that only need to call the
  library no longer pull in FastAPI/uvicorn at import time.

---

## [4.11.0] - 2026-04-21

### Added

- **Sycophancy phrase detector** (`phrase_detector.py`) -- heuristic
  pass over LLM outputs to flag flattery / capitulation / over-eager
  agreement language.
- **`llm.response` event kind** -- first-class event in the governance
  layer. Policies can match on `llm.response` and inspect the response
  string via signal helpers (e.g. `contains_phrase("absolutely")`).
- Governance lint extended to validate `llm.response` policies.

---

## [4.10.0] - 2026-04-17

### Added
- `--error-on CODES` CLI flag for `nous governance lint` -- elevate non-error rules to failure (e.g. `--error-on L010,L007`). Exit 2 on invalid rule codes.
- `nous verify` now runs governance lint after formal verification. Errors fail the build by default. New flags: `--no-lint`, `--lint-strict`, `--lint-error-on`.
- LSP server emits lint diagnostics with source `nous.lint`. Visible as red/amber/blue squiggles in VS Code (L008 error, L010 warning, L007 info).
- New module `governance_simulator.py` -- safe-eval engine for what-if policy evaluation. Data fields become bare names in signal namespace.
- New HTTP endpoint `POST /v1/governance/simulate` -- simulate an event against declared policies. Error codes SIM001/SIM002/SIM003.
- New IDE element: EVENT SIMULATION strip in Governance tab with kind/data inputs and color-coded fired/skipped matches.
- New constant `VALID_RULE_CODES` and helper `_parse_rule_codes()` in `governance_lint`.
- New template `governance_demo.nous` with 5 policies across 3 event kinds.

### Changed
- `lint_cli()` signature extended with optional `error_on: str | frozenset[str] | None = None`.
- `cmd_verify()` behavior change: files with governance lint errors now fail the build. Use `--no-lint` to restore pre-4.10.0 behavior.

### Stats
- Tests: 163 -> 212 (+49)
- Regression templates: 52/52 byte-identical
- Codegen touch: zero
- New modules: 1 (`governance_simulator`)
- New tests files: 3 (`test_governance_simulator`, `test_verify_lint_integration`, `test_lsp_lint_integration`)

## [4.9.1] - 2026-04-17

### Fixed

- **Missing module in wheel**: `governance_lint.py` was not listed in
  `[tool.setuptools].py-modules` despite being introduced in v4.9.0.
  Fresh PyPI installs of 4.9.0 raised `ImportError` when running
  `nous governance lint` or calling `POST /v1/governance/lint`.
- v4.9.0 is broken on PyPI; users should install v4.9.1 or higher.

---


## [4.9.0] - 2026-04-17

### Added -- `nous governance lint` CLI

Static analysis for NOUS policy declarations. New subcommand:

    nous governance lint <file.nous> [--format text|json] [--strict]

Rule catalog (L000-L100):

- **L000** file not found
- **L001** duplicate policy name
- **L002** empty policy name
- **L003** invalid action (must be log_only/intervene/block/abort_cycle/inject_message)
- **L004** weight out of range (0.0, 10.0]
- **L006** empty signal expression
- **L007** unknown event kind (info)
- **L008** `inject_message` policy missing `message` field
- **L009** no policies in file (warn)
- **L010** reserved name prefix `__` (warn)
- **L011** negative window
- **L012** literal `True`/`False` signal (always/never fires)
- **L100** parse error

Output: text (default) or machine-readable JSON. `--strict` promotes warnings to non-zero exit for CI pipelines.

### Added -- Interactive Governance tab in IDE (`/ide`)

Sixth tab alongside Editor/Verify/Graph/Architecture Diff/Chat. Two-column layout:

- **Policies** (left): declared policies with color-coded action badges (red for block/abort_cycle, amber for intervene, purple for inject_message, blue for log_only), weight, kind, signal expression.
- **Lint** (right): live static analysis with severity-coded issues (ERR / WARN / INFO), rule code, policy name, message.

Auto-refreshes when the tab is clicked (debounced 150ms). Manual REFRESH button. Reads source via `monaco.editor.getEditors()[0].getValue()`.

### Added -- New backend endpoint

- **POST `/v1/governance/lint`**: exposes `GovernanceLinter.lint_source()`. Request `{source: str, strict: bool}`. Response: full `LintReport` as JSON plus `would_fail_strict` flag. API-key protected, rate-limited 60/min. Error codes LNT001 (module missing) / LNT002 (internal error).

### Tests

- 37 new tests in `tests/test_governance_lint.py`.
- Total test count: **126 -> 163** (+37).
- 52/52 regression templates remain byte-identical (zero codegen impact).

### Architecture notes

- Linter uses `parse_nous()` directly instead of `PolicyInspector` so it can inspect `inject_as`, `message`, `window`, `description` fields that `PolicyInfo` strips.
- Empty/whitespace source short-circuits to L009 instead of L100 parse error for cleaner UX.
- New files: `governance_lint.py`, `tests/test_governance_lint.py`.

---

## [4.8.3] - 2026-04-17

### Fixed

- **Missing dependency**: `pyyaml` was not declared in `pyproject.toml`
  dependencies despite being required by `risk_engine.py` (since v4.5.0).
  Fresh installs from PyPI failed with `ModuleNotFoundError: No module named 'yaml'`
  when importing any governance module.
- `pyyaml>=6.0` is now an explicit core dependency.

### Notes

No functional code changes. v4.8.2 is broken on PyPI for clean installs;
users should install v4.8.3 or higher.

---

## [4.8.2] - 2026-04-17

### Added -- Phase G Layer 4.5: prompt-hash recompute on inject_message

When an `inject_message` policy triggers and modifies the outgoing LLM
messages, the `llm.request` event now carries three additional fields:

- `prompt_hash_post_inject`: sha256 of the canonical payload after injection
- `injected_role`: the role (`system` or `user`) that was injected
- `injected_policies`: list of policy names that caused the injection

The original `prompt_hash` (used as the replay match key) is unchanged, so
all existing recorded logs remain playable. The new fields are emitted
**only** when injection actually occurs, preserving byte-identical
codegen output for every template without inject_message policies
(52/52 regression templates verified).

### Tests

- New `test_11_llm_request_event_has_post_inject_hash`
- New `test_12_no_inject_no_rehash_fields`
- New `test_13_post_inject_hash_matches_injected_messages`
- `tests/test_inject_message.py`: 27 -> 39 checks (all green)

### Compliance

This closes the audit gap where the recorded prompt hash did not reflect
the actual content sent to the LLM after governance-driven injection.
Auditors can now verify both what was requested and what was ultimately
transmitted.

---

## [4.8.0] - 2026-04-17

### Added - Phase G Layer 4: Governance Dashboard
- `governance.py`: PolicyInspector, GovernanceLog, GovernanceStats, InterventionRecord
- `GET /v1/governance/policies` - list active policies per world template
- `GET /v1/governance/interventions` - query intervention events from replay logs
- `GET /v1/governance/stats` - aggregated governance statistics
- `nous governance policies <file.nous>` - CLI policy inspector
- `nous governance inspect <log>` - CLI intervention event viewer
- `nous governance stats <log>` - CLI governance stats
- 30 governance dashboard tests (10 test functions, 30 assertions)
- `_signal_to_str()` - human-readable signal rendering from AST



## [4.7.0] - 2026-04-17
### Added - Phase G Governance, Layer 3: Intervention Primitive + Runtime Hook
- **`intervention.py`** - new module with `InterventionEngine`, `InterventionOutcome`, `InterventionError`, `InterventionBlocked`, `InterventionAborted`
  - Synchronous hot-path check with no-op mode when no rules loaded
  - Action priority resolution: `abort_cycle > block > inject_message > intervene > log_only`
  - `inject_message` stubbed to log_only for v4.7.0 (full semantics deferred to Layer 4)
- **`replay_runtime.py`** - `ReplayContext` gains `intervention_engine` param + `set_intervention_engine()` setter
  - Pre-emit hook at 3 sites: `sense.invoke`, `llm.request` (blocks cost before spend), `memory.write`
  - `governance.intervention` audit event emitted on every triggering (record mode only)
  - `block` raises `InterventionBlocked`, `abort_cycle` raises `InterventionAborted`
  - Replay + off modes: zero intervention logic (determinism preserved)
- **`risk_engine.py`** - predicate namespace expansion
  - `event.data` string-identifier keys now exposed as bare names in predicate scope
  - `cost > 0.10` works identically in `.nous` signals and YAML predicates
  - Reserved names (event fields, stats, `value`) take precedence on collision
  - Fully backward compatible - `data.get('cost', 0)` style YAML rules unchanged
- **`codegen.py`** - runtime engine wiring
  - Emits `from intervention import InterventionEngine` + `_INTERVENTION_ENGINE = InterventionEngine(_POLICIES, _POLICY_ACTIONS)` when policies exist
  - Emits `rt.replay_ctx.set_intervention_engine(_INTERVENTION_ENGINE)` in both simple and distributed `build_runtime()` paths
  - **Zero bytes emitted when no policies declared** - 40 regression templates byte-identical
- **`nous_api.py`** - `/v1/chat` maps `InterventionBlocked`/`InterventionAborted` to HTTP 422
  - Structured payload: `action`, `policies`, `score`, `reasons`, `triggering_event_kind`
  - Codes: `CHAT_INTERVENTION_BLOCKED`, `CHAT_INTERVENTION_ABORTED`
- **`tests/test_intervention.py`** - 10/10 E2E
  - All 5 actions exercised (log_only, intervene, inject_message, block, abort_cycle)
  - LLM block verified to prevent cost spend (execute() never runs)
  - Action priority resolution, codegen emission, generated module load
### Stability
- **40 regression templates byte-identical** throughout all 8 patches (54, 54b, 55, 56, 57c, 58, 59, 60)
- All 43 previous tests remain green
- **53 total replay+governance tests** (43 previous + 10 Intervention)
### Governance loop closed
- Layer 1 (RiskEngine, v4.5.0) + Layer 2 (Policy DSL, v4.6.0) + Layer 3 (Runtime enforcement, v4.7.0)

## [4.6.0] - 2026-04-17
### Added -- Phase G Governance, Layer 2: Policy DSL
- **Grammar extension** -- `policy NAME { ... }` blocks inside `world`
  - Keywords: `policy` | `πολιτική` (POLICY.2 terminal)
  - Clauses: `kind`, `signal`, `window`, `weight`, `action`, `description`
  - Actions: `log_only`, `intervene`, `block`, `inject_message`, `abort_cycle`
  - **Native NOUS expressions** as signals -- type-checked at parse time, not runtime strings
- **AST nodes** -- `PolicyNode` (Pydantic V2) with `PolicyAction` Literal enum
  - Rejects invalid actions at construction time (compile-time type safety)
  - `WorldNode.policies: list[PolicyNode]` default empty
- **Validator** -- `_check_policies()` with 5 error codes
  - PL001 duplicate name, PL002 missing signal, PL003 weight range, PL004 negative window, PL005 empty kind
- **Codegen emission** -- `_emit_policy_constants()`
  - Emits `_POLICIES: list[RiskRule] = [...]` + `_POLICY_ACTIONS: dict[str, str]`
  - Imports `risk_engine.RiskRule` only when policies present
  - Reuses `_expr_to_python` for signal -> predicate translation (binop, not, compare)
  - **Zero bytes emitted when no policies declared** -> 40 regression templates byte-identical
- **RiskRule** -- extended with `action: str = "log_only"` field (backward compatible)
  - `from_dict` reads optional `action` from YAML
  - Existing YAML rules continue to work unchanged
- **`tests/test_policy_grammar.py`** -- 10/10 E2E
  - Parse, AST typing, defaults, validator positive+negative, codegen emission, zero-output-without-policies, runtime RiskRule instantiation, py_compile

### Stability
- **40 regression templates remain byte-identical** -- the critical gate
- All previous tests green: Foundation 7/7, Phase C 10/10, Phase D 6/6, Risk 10/10
- **43 total replay+governance tests** (7 + 10 + 6 + 10 + 10)

### Why 4.6.0 (minor bump)
Layer 2 closes the loop: policies now live in source code as first-class constructs,
compiled into the same `RiskRule` runtime used by Layer 1. Rules written in `.nous`
and rules loaded from YAML merge into a unified governance surface.
Layer 3 (Intervention primitive + runtime hook) follows in 4.7.0.


## [4.5.0] - 2026-04-17
### Added -- Phase G Governance, Layer 1: RiskEngine
- **`risk_engine.py`** -- runtime risk assessment over replay event logs
  - `RiskRule` (dataclass) -- YAML-configurable rule: `kind_filter`, `predicate`, `weight`, `window`, `extract`
  - `RiskAssessment` -- per-event score in [0,1] with `triggered_rules` + `reasoning`
  - `RiskReport` -- aggregate over a full log (max/mean score, rule hits, per-event detail)
  - `RiskEngine.assess(event)` and `assess_log(path)` public API
  - Sandboxed predicate eval (no `__` names, no builtins) -- safe to load untrusted rule YAML
  - Rolling per-(soul, rule) statistics for drift detection
- **`risk_rules.yaml`** -- 7 default rules: `high_llm_cost`, `llm_token_burst`, `sense_error`, `memory_write_burst`, `cycle_duration_spike`, `llm_error`, `response_length_anomaly`
- **`nous replay <log> --risk-report`** -- new CLI mode
  - `--rules YAML` -- load custom ruleset
  - `--json` -- machine-parseable output for CI/CD
  - `--verbose` -- per-event triggered rows
  - Exit 0 = clean, 5 = triggered, 1 = I/O error
- **`tests/test_risk_engine.py`** -- 10/10 E2E: default rules, clean log, each rule fires, custom YAML, sandbox escape blocked, JSON roundtrip

### Stability
- Zero changes to existing code -- pure additive layer
- 40 regression templates remain byte-identical
- Phase A 7/7, Phase C 10/10, Phase D 6/6, Risk 10/10 -- all green
- 33 total replay+governance tests

### Why 4.5.0 (minor bump)
Phase G (Governance) is a new capability layer, not a patch to Replay. Layer 1 ships the foundation (scoring); Layers 2-4 (grammar `law` blocks, `Intervention` primitive, dashboard) will follow in 4.6.0 / 4.7.0 / 4.8.0.


## [4.4.3] - 2026-04-17
### Added
- **Phase D -- LLM Replay in API** -- chat endpoint now supports deterministic LLM replay
- **`ReplayContext.record_or_replay_llm`** -- coroutine wrap for any async LLM call
  - Events: `llm.request`, `llm.response`, `llm.error`
  - Match key: `sha256(provider | model | canonical(messages) | temperature)[:16]`
  - Prompt hash mismatch raises `ReplayDivergence`
  - Preserves cost, tokens_in, tokens_out, tier, elapsed_ms in recorded response
- **`ChatRequest`** extended with three optional fields: `replay_mode` (off|record|replay), `replay_log`, `replay_seed_base`
- **`tests/test_replay_phase_d.py`** -- 6-step E2E harness (OFF passthrough, record roundtrip, replay hit, prompt-hash divergence, error record+replay, seed determinism)

### Changed
- `/v1/chat` handler wraps the tier-call loop under `ReplayContext` when `replay_mode != "off"`; default behavior unchanged

### Stability
- 40 regression templates remain byte-identical
- Phase A foundation: 7/7, Phase C E2E: 10/10, Phase D E2E: 6/6 -- all green


## [1.4.0] - 2026-04-12

### Added
- **LALR parser** -- 90.6x faster than Earley (3.3ms vs 324ms per parse)
- **Multi-world execution** -- `nous run a.nous b.nous` runs worlds concurrently via asyncio.TaskGroup
- **multiworld.py** -- WorldInstance, SharedChannelBus, MultiWorldRunner
- **Constitutional guards** -- C001 (NoLiveTrading enforcement), C003 (MaxPositionSize warning), C004 (MaxDailyLoss warning)
- **ConstitutionalGuard class** in codegen -- position check, daily loss circuit breaker, audit log
- **ccxt RSI-14** -- Real OHLCV from Binance/Bybit/Gate/KuCoin/OKX with Wilder smoothing
- **Exchange fallback chain** -- 5 exchanges, contract address detection, exotic quote skip
- **`_sense_*` methods** -- Per-soul tool delegation to `self._runtime.sense()`
- **`WORLD_CONFIG` dict** -- World config + env vars accessible in generated code
- **`model_rebuild()`** -- After every Pydantic message class in codegen
- **infra_monitor.nous** -- Example infrastructure monitoring world

### Changed
- **nous.lark** -- Keyword priority `.2`, `remember_set`/`remember_add` split, `then_block`/`else_block` sub-rules
- **parser.py** -- Zero workarounds, `_strip()` helper, `string_lit` returns `{"kind": "string_lit", "value": "..."}`
- **codegen.py** -- `self` -> `self.name`, `.where()` -> `.filter()`, runtime integration in `run_world()`
- **validator.py** -- Recursive tool scanning in if/for bodies, `_get_bool_law()`/`_get_currency_law()` helpers
- **cli.py** -- v1.4.0, `nargs="+"` for multi-file support
- **gate_alpha_scan.py** -- Pair format: `symbol/quote` instead of contract address
- **fetch_rsi.py** -- Full rewrite with ccxt async

### Fixed
- `self` in .nous generating Python object instead of soul name string
- `.where(field > val)` crash -- ToolResult has `.filter()` not `.where()`
- `world.config.X` generating undefined `world_config` variable
- Channels not connected to runtime
- Pydantic forward refs crash in dynamic import (model_rebuild fix)

## [1.1.0] - 2026-04-11

### Added
- Initial grammar, parser, AST nodes, validator, codegen
- CLI with compile/run/validate/evolve/nsp/info/bridge commands
- NSP protocol (70% token savings)
- Aevolver DNA mutation engine
- Migration tool (106 agents from YAML/TOML)
- VS Code extension
- Gate Alpha example (4 souls: Scout, Quant, Hunter, Monitor)

## [1.0.0] - 2026-04-10

### Added
- Project inception
- Grammar design (Lark EBNF)
- Core AST node definitions
<!-- __changelog_ascii_fold_s84_v1__ -->
