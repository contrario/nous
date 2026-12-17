# Verifying a NOUS Release

The auditor's procedure. Every command below is what a third party actually
types: from a fresh empty directory, with only what can be downloaded from a
public URL, with no NOUS install, no producer knowledge, and no renaming.

Four artifact classes are published. Each is independently verifiable and each
carries its own boundary. Only one of them carries a PROVES leg (Section 3);
the others EVIDENCE.

Requirements: Python 3 and the `cryptography` package. Sections 1, 2, 3 and 4
need network access to fetch the artifacts; the verification itself is offline
once the bytes are on disk. No solver. No NOUS install.

    pip install 'cryptography>=42'

## The test this document is written against

    A fresh empty directory, the public URL, the published instructions, and
    nothing else -- then assert exit 0.

Every command in this document was run exactly that way, against the live
public site, before the document was written. A procedure that has only ever
been run by the producer, on the producer's machine, with the producer's
knowledge, is not a procedure a stranger can follow.

## 0. First, check that the surface refuses what it does not have

<!-- __s237_p2_surface_negative_control_v1__ -->

Before fetching anything, ask the site for an artifact that cannot exist. A
published evidence surface must answer `404`.

    curl -s -o /dev/null -w "%{http_code}\n" \
        https://nous-lang.org/.well-known/nous/release-vsa/9.99.9/index.json

Expect `404`.

A `200` here is the finding, and it is worse than a missing file. It means the
site is answering every unresolved path under `/.well-known/` with its homepage,
and `curl -f` cannot see it: `-f` fails on a 4xx, and there is no 4xx. Every byte
you fetch in Sections 1 to 4 would then be a web page wearing the name of a signed
artifact. If you get a `200`, stop. Nothing below is meaningful against that
surface.

Anything that is neither `404` nor `200` -- a timeout, a `5xx`, a WAF block, a DNS
failure -- is INCONCLUSIVE, and inconclusive is not a pass. A control that goes
green when the network is down is not a control.

`scripts/cold_audit.py` (Section 5) runs this check first and audits no class
until the surface answers `404`.

## 1. Release VSA (one bundle per release)

The release operator's signed endorsement that a published PyPI wheel and sdist
carry the federation attestations the project relies on: a SLSA build
provenance (keyless GitHub Actions, Fulcio/Rekor) and a PEP 740 PyPI publish
attestation, both naming those exact bytes.

Served at: `https://nous-lang.org/.well-known/nous/release-vsa/<version>/`

| file | what it is |
|------|------------|
| `index.json` | artifact index: names, digests, URLs, policy, boundary |
| `build-vsa.intoto.json` | the DSSE-wrapped in-toto VSA, under the name the verifier reads |
| `nous_lang-<version>.build-vsa.intoto.json` | the same VSA bytes, version-named |
| `verify_build_vsa_offline.py` | the self-contained offline verifier (cryptography + stdlib) |
| `release-verifier-key.json` | the pinned release-operator public key |
| `nous_lang-<version>.rekor-v2-bundle.json` | Rekor v2 inclusion proof, C2SP checkpoint, RFC 3161 timestamp |

Each file has a `<name>.sha256` sidecar.

### 1.1 Fetch the bundle and check the sidecars

    V=12.0.0
    B=https://nous-lang.org/.well-known/nous/release-vsa/$V
    mkdir rel && cd rel
    for f in index.json \
             build-vsa.intoto.json build-vsa.intoto.json.sha256 \
             verify_build_vsa_offline.py verify_build_vsa_offline.py.sha256; do
        curl -fsSLO "$B/$f"
    done
    sha256sum -c build-vsa.intoto.json.sha256 verify_build_vsa_offline.py.sha256

Expect `OK` for both, exit `0`.

### 1.2 Fetch the wheel, and bind it yourself

The VSA names the wheel and the sdist as its subjects. The verifier re-derives
every named subject that is present in the directory, and requires at least
one; it does not fetch. The bundle does not ship the wheel, by design -- you
should verify the bytes you will actually install, not a copy this project
mirrors for you.

Fetch the wheel with pip, into this directory:

    pip download nous-lang==$V --no-deps --only-binary :all: -d .

The verifier of 1.3 hashes it and compares the digest with the wheel subject
of the signed VSA; a wheel whose bytes differ fails there. That comparison is
the binding, and it rests on the signed VSA.

`index.json` is not signed: take no digest from it to decide anything. The
INDEX leg of `nous build-attest-verify` (1.5) derives it again from the inputs
that command has verified and fails unless the bytes are equal, emittedAt
aside (docs/RELEASE_INDEX_CLOSURE_DESIGN.md). Only a nous-lang release that
carries the leg runs it; an older one does not read the file.
<!-- __s502_guide_1_2_v1__ -->

### 1.3 Run the verifier bare

    python3 verify_build_vsa_offline.py

Expect exit `0` and `VERDICT: PASS`, reporting `1 of 2 named subject(s)
re-derived` (the sdist is the second subject; fetch it too with
`--no-binary :all:` if you want `2 of 2`).

| exit | meaning |
|------|---------|
| `0` | PASS: the signature verifies against the key the served verifier carries, verifier identity and policy match the pinned ones, and at least one named subject re-derived from local bytes |
| `1` | FAIL: signature invalid, wrong verifier identity, wrong policy, a locally-present subject digest mismatched, or the recorded `verificationResult` is not `PASSED` |
| `2` | environment/incomplete: `cryptography` missing, no VSA present, or zero named subjects present to re-derive |

The verifier reads `build-vsa.intoto.json` by that exact name, from its own
directory or from a directory passed as `argv[1]`. The bundle ships that name.
Do not rename it.

The key a bare run checks the signature against is the one written into the
`verify_build_vsa_offline.py` you fetched from this site, beside the VSA it
checks. A party that controls the site can replace the VSA and that key
together, and a bare run then passes for bytes the operator never endorsed
(measured 2026-11-30 on a substituted copy of the 11.0.0 directory). Compare
the served key with the one in the wheel you fetched from PyPI in 1.2:

    python3 -I - "nous_lang-$V-py3-none-any.whl" verify_build_vsa_offline.py <<'EOF'
    import sys, zipfile
    def pin(text, name):
        for line in text.splitlines():
            if line.startswith(name + ' = "'):
                return line.split('"')[1]
        return ""
    try:
        w = zipfile.ZipFile(sys.argv[1]).read("cli_verify_release.py").decode()
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit("PIN_UNREAD " + str(exc))
    a = pin(w, "NOUS_RELEASE_PINNED_PUBKEY_B64")
    b = pin(open(sys.argv[2], encoding="utf-8").read(), "_PINNED_RELEASE_PUBKEY_B64")
    print("WHEEL  " + a)
    print("SERVED " + b)
    print("PIN_EQUAL" if a and a == b else "PIN_DIFFER")
    sys.exit(0 if a and a == b else 1)
    EOF

Expect `PIN_EQUAL`, exit `0`. `PIN_DIFFER` or `PIN_UNREAD` exits `1`: stop.
The wheel carries the key in `cli_verify_release.py` from 5.62.0 on; the trees
of 5.60.1 and 5.61.0 have no such module, and for them the federation
attestations of Section 6 are the only root outside this site. The Rekor leg
(1.5) checks the signature against the key in the installed `nous-lang`, not
the served one.
<!-- __s505_guide_1_3_pin_v1__ -->

### 1.4 Boundary

EVIDENCES (Ed25519 authenticity, sha-equality identity). The VSA is signed by
the pinned release-operator key, names the expected verifier identity and
policy, and the subject digests are the exact bytes you fetched.

NOT re-derived by this verifier (toolchain tier). The named SLSA build
provenance and PEP 740 publish attestation are recorded by URL and digest but
are not fetched or signature-checked: `cryptography` and the standard library
cannot reconstruct a keyless Fulcio/Rekor inclusion proof. For the
operator-independent root, verify them directly (Section 6).

PROVES nothing. No Z3 or Farkas leg is carried by this class.

### 1.5 The Rekor leg

`nous_lang-<version>.rekor-v2-bundle.json` carries the Rekor v2 entry for the
VSA payload: the inclusion proof, the log's signed checkpoint (log2025-1), and
an RFC 3161 timestamp. Checking it needs the Sigstore public-good trust root.
This site does not serve one, on purpose: a root fetched from the origin that
serves the bundle lets whoever controls that origin replace both. Take it from
Sigstore's TUF repository, through Sigstore's own client. Python 3.11 or newer
(`nous-lang` requires it).

From the `rel` directory of 1.1:

    curl -fsSLO "$B/nous_lang-$V.rekor-v2-bundle.json"
    curl -fsSLO "$B/nous_lang-$V.rekor-v2-bundle.json.sha256"
    curl -fsSLO "$B/release-verifier-key.json"
    sha256sum -c nous_lang-$V.rekor-v2-bundle.json.sha256
    cd ..
    python3 -m venv v
    v/bin/pip install nous-lang==$V sigstore==4.3.0
    export XDG_CACHE_HOME=$PWD/cache XDG_DATA_HOME=$PWD/data
    v/bin/python -m sigstore plumbing update-trust-root || echo "STOP: the TUF update failed"
    P="$XDG_CACHE_HOME/sigstore-python/tuf/https%3A%2F%2Ftuf-repo-cdn.sigstore.dev"
    v/bin/nous build-attest-verify --bundle-dir rel --pins-dir "$P"

Expect `CONVERGENCE: PASS`, exit `0`: the operator signature (ROOT 1); the
Merkle inclusion, the checkpoint signature and the RFC 3161 timestamp (ROOT 2);
the log's digest equal to the sha256 of the VSA payload (BINDING); and, from
12.0.0 on, `index.json` equal byte for byte to the image of the verified
inputs (INDEX). This procedure ran as written at V=12.0.0 on 2026-12-11
(Server A, a fresh directory, the live site): every leg PASS, exit `0`.
<!-- __s512_dg6_guide_v1__ -->

Stop if `update-trust-root` does not exit `0`. sigstore-python writes its
embedded copy of `trusted_root.json` at that path before it updates, so the
file is there even when no TUF update checked it.

EVIDENCES the inclusion of the VSA payload's digest in the view of the log that
the log key signed, at the time the timestamp authority signed. NOT checked
here: that every client sees the same view of the log. No witness cosignature
is read, so a split view is not excluded. `index.json` is not signed. Where
the installed nous-lang carries the INDEX leg, the matrix shows it: PASS when
the file equals the index derived from the verified inputs, emittedAt aside,
and FAIL fails the convergence; it reads `release-verifier-key.json` and
`verify_build_vsa_offline.py` beside it. `scripts/cold_audit.py` also checks
that its payload digest and its wheel equal the VSA's. PROVES nothing: no Z3
or Farkas leg. <!-- __s502_guide_1_5_tail_v1__ -->

## 2. SLSA provenance (build leg)

Served at: `https://nous-lang.org/.well-known/nous/provenance/`

This mirror carries a SINGLE published bundle (currently `5.58.0`), not one per
release. It is the durable, fetchable demonstration of the provenance format.
The per-release build leg is named in each release VSA's `index.json` under
`kind: "federation_build_leg"`, and is verified through Section 6, not here.

    mkdir prov && cd prov
    B=https://nous-lang.org/.well-known/nous/provenance
    for f in index.json builder-key.json verify_provenance_offline.py \
             nous_lang-5.58.0.provenance.intoto.json \
             nous_lang-5.58.0.tar.gz; do
        curl -fsSLO "$B/$f"
    done
    python3 verify_provenance_offline.py

Expect exit `0` and `VERDICT: PASS`. The bundle ships its own sdist, so one
subject re-derives with no further fetch; the wheel is reported as asserted,
not re-derived.

Boundary: honestly labeled SLSA Build Level 1 -- an ad-hoc operator-run release
script, not a hosted or isolated builder. EVIDENCES Ed25519 authenticity and
sha-equality identity of the confirmed subject. Out of scope, and not claimed:
builder integrity, hermeticity, build isolation, source-to-artifact
reproducibility. PROVES nothing.

## 3. VSA conformance vector (the class that carries a PROVES leg)

Served at: `https://nous-lang.org/.well-known/nous/vsa-vectors/v1/`

The full file table, the reproduction procedure, and the boundary are in
[VSA Conformance Vectors](VSA_CONFORMANCE_VECTORS.md). In short: fetch the
bundle into one directory and run

    python3 -I verify_vsa_offline.py

Expect exit `0`, `VERDICT: PASS`, and stdout byte-identical to the published
`expected_stdout.txt` (`diff` them; the published `expected_exit.txt` is `0`).

<!-- __nt_v3_vector_docs_v1__ -->
v1 is frozen and its verifier reads no arguments, so it passes under any
signer of its bytes. The v3 vector, served at `.../vsa-vectors/v3/`, gives no
PASS without the VSA signer's key: run it as
`python3 -I verify_vsa_offline.py --expect-signer <vectorKeys.vsaPubkeyB64>`
with the key from v3's `index.json`; exit codes 0 PASS, 1 INTEGRITY,
2 ENVIRONMENT, 3 OUTSIDE, the last line naming the class.

That key is served beside the files it checks and identifies no party. A
party that controls this site can replace the bundle, its verifier and its
`index.json` together, and the run still passes with stdout byte-identical to
`expected_stdout.txt` (measured 2026-11-30). With the key from v3's own
`index.json`, a PASS evidences that the vector's files and its verifier agree;
it names no signer. For a key from outside this site, read v3's `index.json`
from the repository at a commit you trust.
<!-- __s505_guide_3_key_v1__ -->

This is the only published class whose verifier re-proves anything: the cost-cap
and coverage Farkas certificates are re-checked offline by exact rational
arithmetic over the standard library's `fractions`, with no solver and no NOUS
install. "Proves" is reserved for those legs and for nothing else in this
document.

## 4. Verifier-digest registry

The signed, Rekor-v2-anchored allowlist of official `verify_offline.py`
template digests.

    curl -fsSLO https://nous-lang.org/.well-known/nous/verifier-registry.json
    curl -fsSLO https://nous-lang.org/.well-known/nous/verifier-registry.json.sha256
    sha256sum -c verifier-registry.json.sha256

Expect `verifier-registry.json: OK`, exit `0`.

That is a transport check and nothing more. It EVIDENCES that the file you
downloaded is the file the sidecar names. It says NOTHING about whether those
are the right bytes: a sidecar regenerated over tampered content is still
consistent with it. The content is bound to the operator by the registry's own
Ed25519 signature and its Rekor v2 anchor -- never by a sidecar. See
[Verifier-Digest Registry](VERIFIER_DIGEST_REGISTRY.md) for the signature and
anchor verification path.

## 5. The operator's own cold audit

`scripts/cold_audit.py` runs the whole of Sections 1 through 4 exactly as
written, from a fresh temporary directory, against the public URLs:

    python3 scripts/cold_audit.py 13.0.0

It ran as written at 13.0.0 on 2026-12-16 (Server B, as nobody, in an
empty environment): RESULT 5/5. <!-- __s516_doc13_v1__ -->

It is a POST-PUBLISH command, and it is deliberately NOT a release phase: at
release time the release VSA is not yet minted and the wheel is not yet on
PyPI, so a release-time check could only pass by constructing its own input --
which is the exact defect this tool exists to catch. If the script and this
document ever disagree, the document is wrong and the script is right about
nothing, because a stranger has only the document.

## 6. What a green result does not mean

The name-to-key binding is OPERATOR-ASSERTED. NOUS runs no CA and certifies no
identity. A signature EVIDENCES that the holder of a key signed those exact
bytes; establishing whose key it is is your out-of-band step, not something any
verifier here performs.

A sidecar is not integrity. `sha256sum -c` agreeing EVIDENCES that a file
matches the digest published beside it. Content is bound to an identity by the
Ed25519 signature and the transparency-log anchor.

The release VSA is an operator root ALONGSIDE the federation roots, not a
second build. For the operator-independent root, verify the federation
attestations yourself, with their own tooling:

    gh attestation verify nous_lang-<version>-py3-none-any.whl -R contrario/nous
    pypi-attestations verify pypi \
        --repository https://github.com/contrario/nous \
        pypi:nous_lang-<version>-py3-none-any.whl

Nothing here attests that any run executed, that any governed action was
appropriate, or that any model behaved as intended.

The evidence layer is a monitor, not a guard. Runtime policy enforcement is
separate: the runtime policy engine gates in record mode when a policy declares
a blocking action (ADR-0010).
