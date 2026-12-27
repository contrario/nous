import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

allowed = {('tests.test_c3_anchors', 'test_production_anchor_end_to_end'): 'live test; pass --run-live to run', ('tests.test_c4_rekor_anchors', 'test_production_rekor_anchor_end_to_end'): 'live test; pass --run-live to run', ('tests.test_s172_p0b2_anchor_orchestrator', 'test_anchor_selfverify_converges_with_real_verifier'): 'durable operator trusted_root.json not present or not readable by this user', ('tests.test_s189_mldsa_cosign', 'test_cosigned_message_byte_exact_kat'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_s189_mldsa_cosign', 'test_key_id_matches_spec_formula'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_s189_mldsa_cosign', 'test_build_verify_round_trip'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_s189_mldsa_cosign', 'test_tamper_root_hash_fails'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_s189_mldsa_cosign', 'test_wrong_name_or_key_ignored'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_s189_mldsa_cosign', 'test_mldsa_line_ignored_by_ed25519_verifier'): 'ML-DSA-44 unavailable (needs cryptography>=49 + PQC OpenSSL)', ('tests.test_trace_bundle_anchor_conformance', 'test_P1_live_full_chain'): 'live test; pass --run-live to run', ('tests.test_trace_bundle_anchor_conformance', 'test_B1_live_imprint_binding'): 'live test; pass --run-live to run'}
expected = "1448594c1e16decdade1a4741fa21c37455f18f27b8d53e3f8a8f155a5be0ef4"
root = Path(sys.argv[1])
ids = []
skipped = 0
for case in ET.parse(root / "full.xml").iter("testcase"):
    key = case.get("classname"), case.get("name")
    ids.append(key)
    if case.find("error") is not None or case.find("failure") is not None:
        raise SystemExit(f"Unsuccessful test {key}")
    skip = case.find("skipped")
    if skip is not None:
        if key not in allowed or allowed[key] != skip.get("message"):
            raise SystemExit(f"Unexpected skip {key}")
        skipped += 1
actual = hashlib.sha256(json.dumps(sorted(ids)).encode()).hexdigest()
if len(ids) != 6125 or len(set(ids)) != 6125 or actual != expected:
    raise SystemExit("Test identity mismatch")
result = dict(tests=len(ids), passed=len(ids)-skipped, skipped=skipped, identities=actual)
print(result)
(root / "verified.json").write_text(json.dumps(result, indent=2))
