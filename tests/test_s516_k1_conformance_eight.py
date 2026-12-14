"""K1 (seat S516): the conformance CLI prints every obligation.

FG-S512-K: ConformanceDetail.ok is the conjunction of eight obligation
booleans, and `nous conformance verify` and `certify` printed six of
them, so a run failing sequence or codegen_binding printed six PASS
marks above "VERDICT: FAIL". These tests read the obligations from
ConformanceDetail.ok's own source, so an obligation added to the
verdict and not printed fails here.  # __s516_k1_test_v1__
"""
from __future__ import annotations

import contextlib
import inspect
import io
import re
import types

import pytest

import cli_conformance
import conformance

FIELDS = re.findall(r"self\.(\w+_ok)\b",
                    inspect.getsource(conformance.ConformanceDetail.ok.fget))
MARK = re.compile(r"^  (\w+) +(PASS|FAIL)$")


def _printed(failing: str) -> list[tuple[str, str]]:
    d = types.SimpleNamespace(realized_total=0, cost_cap=0, errors=[],
                              **{f: f != failing for f in FIELDS})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli_conformance._print_detail(d)
    return [m.groups() for m in map(MARK.match, buf.getvalue().splitlines()) if m]


@pytest.mark.parametrize("failing", FIELDS)
def test_print_detail_marks_each_obligation(failing: str) -> None:
    assert len(FIELDS) == 8
    want = [(f[:-3], "FAIL" if f == failing else "PASS") for f in FIELDS]
    assert _printed(failing) == want


def test_certify_prints_every_folded_obligation() -> None:
    src = inspect.getsource(cli_conformance._print_detail)
    assert [f for f in FIELDS if "detail." + f not in src] == []


def test_verify_prints_every_folded_obligation() -> None:
    src = inspect.getsource(cli_conformance.cmd_conformance)
    assert [f for f in FIELDS if "_mark(detail." + f + ")" not in src] == []


def test_module_docstring_counts_eight() -> None:
    doc = cli_conformance.__doc__
    assert "prints the eight" in doc and "all eight obligations" in doc
    assert " six " not in doc and "the six\n" not in doc
