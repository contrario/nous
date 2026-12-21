import json

import pytest

from test_s177_cli_continuity import _AUD, _ISS, _build_two_link_ledger, _keys, _run


@pytest.fixture
def ledger(tmp_path, capsys):
    path = _build_two_link_ledger(tmp_path, *_keys(tmp_path))
    capsys.readouterr()
    return path


def verify(path):
    return ["continuity", "verify", "--ledger", str(path), "--evidence-report"]


@pytest.mark.parametrize("flag", [
    "--witness-key", "--witness-name", "--prior-checkpoint", "--log-key",
])
def test_checkpoint_options_require_separate_verification(ledger, capsys, flag):
    rc = _run(verify(ledger) + ["--json", flag, "unused"])
    captured = capsys.readouterr()
    assert rc == 2
    assert "--evidence-report" in captured.err
    assert not captured.out


def test_json_required(ledger):
    assert _run(verify(ledger)) == 2


@pytest.mark.parametrize("key", [True, False])
def test_report_in_chain_order(ledger, capsys, key):
    (ledger / "001" / "receipt.jws").unlink()
    (ledger / "000").rename(ledger / "zzz")
    args = verify(ledger) + ["--json"]
    if key:
        args += ["--key", str(ledger.parent / "cp_pub.pem"), "--iss", _ISS, "--aud", _AUD]
    assert _run(args) == 0
    data = json.loads(capsys.readouterr().out)
    report = data.pop("evidence_report")
    assert [r["link"] for r in report["links"]] == data["order"]
    expected = ["VERIFIED" if key else "NOT_CHECKED", "ABSENT"]
    assert [r["counterparty_receipt"] for r in report["links"]] == expected
    for field in ("freshness", "completeness", "receiver_ack"):
        assert report[field] == "UNKNOWN"
    args.remove("--evidence-report")
    assert _run(args) == 0
    assert json.loads(capsys.readouterr().out) == data


def test_failed_input_has_no_positive_report(ledger, capsys):
    (ledger / "001" / "trace.json").unlink()
    assert _run(verify(ledger) + ["--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["verdict"] == "FAIL"
    assert "evidence_report" not in data
