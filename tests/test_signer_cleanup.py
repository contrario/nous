from unittest.mock import Mock

import pytest

import uds_signer_client as client
from trace_bridge import TraceBridge, TraceBridgeError, _Key, InProcessSigner, TAG_CKPT


@pytest.mark.parametrize("failure", ["connect", "refused", "eof", "malformed"])
def test_failed_client_releases_socket(monkeypatch, failure):
    conn = Mock()
    monkeypatch.setattr(client.socket, "socket", Mock(return_value=conn))
    if failure == "connect":
        conn.connect.side_effect = ConnectionRefusedError()
    reply = {"refused": {"err": "refused"}, "malformed": {}, "eof": None}
    monkeypatch.setattr(client, "_recv", lambda sock: reply.get(failure))
    with pytest.raises(ConnectionRefusedError if failure == "connect" else TraceBridgeError):
        client.UdsSignerClient("unused")
    conn.close.assert_called_once_with()


@pytest.fixture
def signer(monkeypatch):
    key = _Key.generate()
    proxy = Mock(key_id=key.kid, public_key_hex=key.pub.hex())
    proxy.sign_event.side_effect = InProcessSigner(key).sign_event
    proxy.sign_checkpoint.side_effect = lambda value: key.sign(TAG_CKPT, value)
    monkeypatch.setattr(client, "UdsSignerClient", lambda path: proxy)
    return proxy


def bridge(tmp_path):
    return TraceBridge(str(tmp_path / "pack"), "actor", [], str(tmp_path / "keys"),
                       signer_socket="unused")


def test_failed_bridge_creation_closes_signer(tmp_path, signer):
    signer.public_key_hex = "bad hex"
    with pytest.raises(ValueError):
        bridge(tmp_path)
    signer.close.assert_called_once_with()


def test_explicit_finalize_closes_once(tmp_path, signer):
    with bridge(tmp_path) as br:
        br.finalize()
        br.finalize()
        assert br._trace_f.closed
        signer.close.assert_called_once_with()
    signer.close.assert_called_once_with()


def test_checkpoint_error_closes_resources(tmp_path, signer):
    signer.sign_checkpoint.side_effect = RuntimeError("checkpoint failed")
    with pytest.raises(RuntimeError, match="checkpoint failed"):
        with bridge(tmp_path) as br:
            pass
    assert br._trace_f.closed
    signer.close.assert_called_once_with()


def test_body_error_preserved_on_signer_failure(tmp_path, signer):
    with pytest.raises(ValueError, match="body"):
        with bridge(tmp_path) as br:
            signer.sign_event.side_effect = RuntimeError("signer failed")
            raise ValueError("body")
    assert br._trace_f.closed
    signer.close.assert_called_once_with()


def test_direct_finalize_failure_closes_without_claiming_success(tmp_path, signer):
    br = bridge(tmp_path)
    signer.sign_checkpoint.side_effect = RuntimeError("checkpoint failed")
    with pytest.raises(RuntimeError, match="checkpoint failed"):
        br.finalize()
    assert br._trace_f.closed
    assert not br._finalized
    with pytest.raises(TraceBridgeError, match="closed"):
        br.finalize()
    signer.close.assert_called_once_with()


def test_run_start_failure_releases_resources(tmp_path, signer, monkeypatch):
    opened = []

    def fail_start(self, *args, **kwargs):
        opened.append(self._trace_f)
        raise RuntimeError("run_start failed")

    monkeypatch.setattr(TraceBridge, "_emit", fail_start)
    with pytest.raises(RuntimeError, match="run_start failed"):
        bridge(tmp_path)
    assert opened[0].closed
    signer.close.assert_called_once_with()
