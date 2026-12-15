"""S512 F17: recorded output tokens are billed tokens. OpenAI, DeepSeek
and Anthropic report reasoning tokens inside the output tokens they
bill, and LangChain's UsageMetadata.output_tokens is the sum of every
output type. The reasoning multiplier turns declared (visible) output
into billed output in the static bound; the realized side no longer
charges it a second time, and discharge compares recorded output with
max_out x mult. Certificates of schema 5 carry this; a certificate of
schema 4 or less is recomputed under the formula it was signed with.
__s512_f17_billed_v1__"""
import dataclasses
import hashlib  # __s516_b1_spec_version_free_v1__
import tomllib
from datetime import date
from decimal import Decimal
from fractions import Fraction

import pytest

import _version  # __s516_b1_spec_version_free_v1__
import conformance
import conformance_verifier
import offline_verifier_builder
import pricing
import vsa_verifier
import test_nt_v2_recompute as v2
from conformance import verify_conformance
from nous_trace import TraceEnvelope

DAY = date(2026, 4, 28)
TABLE = """\
_schema_version = "2.0"
_currency = "USD"
[models."m5"]
provider = "test"
pricing_model = "per_token"
input_per_1m = "0.55"
output_per_1m = "2.20"
reasoning_token_multiplier = "5.0"
verified_date = "2026-04-28"
[models."m1"]
provider = "test"
pricing_model = "per_token"
input_per_1m = "1.00"
output_per_1m = "5.00"
reasoning_token_multiplier = "1.0"
verified_date = "2026-04-28"
"""
SRC = ("world W {\n    cost_cap: 1.00 USD\n    max_ticks: 5\n}\n"
       "soul R {\n    mind: m5 @ Tier1\n    tokens: input=1000 output=1000\n}\n"
       "soul P {\n    mind: m1 @ Tier1\n    tokens: input=1000 output=1000\n}\n")
# The spec's canonical text carries the NOUS version on its NV: line,
# so its digest moves at every release; the static side is pinned
# without that line (seat S516, B1).  # __s516_b1_spec_version_free_v1__
SPEC_SHA_NO_NV = "3c16469d8c88ad5806ac6e35fc8bf8126b0bce4b1b56dec1ce17567fb5dccf85"
BILLED = Fraction(143, 20000)
LEGACY = Fraction(671, 20000)


@pytest.fixture(scope="module")
def world():
    table = pricing.PricingTable.model_validate(tomllib.loads(TABLE))
    spec, man = v2._world(SRC, table, DAY)
    return table, spec, man


def _detail(world, events):
    table, spec, man = world
    env = TraceEnvelope.model_validate(v2._trace_doc(spec, events))
    return verify_conformance(env, man, spec, table)


def _r3000(world):
    return v2._trace_doc(world[1], [v2._ev(0, 0, "R", it=1000, ot=3000)])


def _cert(schema, realized, discharge):
    return {"certificate_schema_version": schema,
            "realized_total": str(Decimal(realized.numerator)
                                  / Decimal(realized.denominator)),
            "binding_ok": True, "surface_ok": True,
            "assumption_discharge_ok": discharge, "bound_transfer_ok": True}


def _recompute(world, cert):
    _, spec, man = world
    return conformance._conf_recompute(
        dataclasses.asdict(man), cert, _r3000(world), spec.canonical_str())


def test_b01_billed_realized_and_discharge(world):
    d = _detail(world, [v2._ev(0, 0, "R", it=1000, ot=3000)])
    assert Fraction(Decimal(d.realized_total)) == BILLED
    assert d.assumption_discharge_ok is True and d.bound_transfer_ok is True


def test_b02_over_max_out_times_mult(world):
    d = _detail(world, [v2._ev(0, 0, "R", it=1000, ot=5001)])
    assert d.assumption_discharge_ok is False
    assert any("output_tokens 5001 > max 1000 x 5.0" in e for e in d.errors)


def test_b03_mult_one_unchanged(world):
    d = _detail(world, [v2._ev(0, 0, "P", it=1000, ot=1001)])
    assert any(e.endswith("output_tokens 1001 > max 1000") for e in d.errors)
    d = _detail(world, [v2._ev(0, 0, "P", it=900, ot=400)])
    assert Fraction(Decimal(d.realized_total)) == Fraction(29, 10000)


def test_b04_schema_is_5():
    assert conformance.CERTIFICATE_SCHEMA_VERSION == 5


def test_b05_schema_5_certificate_recomputes_billed(world):
    r = _recompute(world, _cert(5, BILLED, True))
    assert r[0] == "recomputed" and r[1]["disagree"] == []


def test_b06_schema_4_certificate_keeps_its_formula(world):
    r = _recompute(world, _cert(4, LEGACY, False))
    assert r[0] == "recomputed" and r[1]["disagree"] == []


def test_b07_schema_4_certificate_with_billed_values_disagrees(world):
    r = _recompute(world, _cert(4, BILLED, True))
    text = " ".join(r[1]["disagree"])
    assert "realized_total" in text and "assumption_discharge_ok" in text


def test_b08_region_default_equals_online(world):
    _, spec, man = world
    got = conformance._conf_rc_obligations(
        dataclasses.asdict(man), _r3000(world), spec.canonical_str())
    assert got[0] == "ok" and got[2] == BILLED
    assert got[1]["assumption_discharge_ok"] is True


@pytest.mark.parametrize("name", ["vsa", "standalone", "anchored"])
def test_b09_region_copies_equal_canonical(name):
    text = {"vsa": vsa_verifier.VSA_VERIFY_OFFLINE_PY,
            "standalone": conformance_verifier.CONFORMANCE_VERIFY_OFFLINE_PY,
            "anchored": offline_verifier_builder.build_conformance_verifier_v2(
                "{}")}[name]
    canon = (v2.REPO / "conformance.py").read_text(encoding="utf-8")
    assert v2._region(text) is not None
    assert v2._region(text) == v2._region(canon), name


def test_b10_static_side_unchanged(world):
    _, spec, _ = world
    c = spec.canonical_str()  # __s516_b1_spec_version_free_v1__
    assert [x for x in c.split("\n") if x.startswith("NV:")] == ["NV:" + _version.__version__]
    rest = "\n".join(x for x in c.split("\n") if not x.startswith("NV:"))
    assert hashlib.sha256(rest.encode("utf-8")).hexdigest() == SPEC_SHA_NO_NV
    assert spec.sha256() == hashlib.sha256(c.encode("utf-8")).hexdigest()
    souls = conformance._conf_rc_parse_canon(spec.canonical_str())["souls"]
    assert souls["R"][4] == 5 and souls["P"][4] == 1
