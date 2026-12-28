from pathlib import Path
import shutil
import subprocess

import pytest


class LocalTSA:
    def __init__(self, path: Path):
        if not shutil.which("openssl"):
            pytest.skip("OpenSSL CLI required for local timestamp issuance")
        self.path = path
        path.mkdir(mode=0o700)
        self._run("req", "-new", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                  "-nodes", "-keyout", "ca.key", "-out", "ca.pem", "-days", "2",
                  "-subj", "/CN=NOUS test root", "-addext", "basicConstraints=critical,CA:TRUE",
                  "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        self._run("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                  "-nodes", "-keyout", "tsa.key", "-out", "tsa.csr", "-subj", "/CN=NOUS test TSA")
        (path / "signer.cnf").write_text(
            "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
            "extendedKeyUsage=critical,timeStamping\n")
        self._run("x509", "-req", "-in", "tsa.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
                  "-set_serial", "2", "-days", "1", "-out", "tsa.pem", "-extfile", "signer.cnf")
        self.root = (path / "ca.pem").read_text()
        (path / "serial").write_text("01\n")
        (path / "tsa.cnf").write_text(
            "[tsa]\ndefault_tsa=local\n[local]\nserial=serial\nsigner_cert=tsa.pem\n"
            "signer_key=tsa.key\nsigner_digest=sha256\ndefault_policy=1.2.3.4.1\n"
            "digests=sha256\nordering=no\ntsa_name=yes\ness_cert_id_chain=no\n")

    def _run(self, *args):
        result = subprocess.run(["openssl", *args], cwd=self.path, capture_output=True, timeout=15)
        assert not result.returncode, result.stderr.decode()

    def issue(self, data: bytes) -> bytes:
        (self.path / "data.bin").write_bytes(data)
        self._run("ts", "-query", "-data", "data.bin", "-sha256", "-cert", "-out", "req.tsq")
        self._run("ts", "-reply", "-config", "tsa.cnf", "-queryfile", "req.tsq",
                  "-token_out", "-out", "token.der")
        self._run("ts", "-verify", "-token_in", "-in", "token.der", "-data", "data.bin",
                  "-CAfile", "ca.pem")
        return (self.path / "token.der").read_bytes()


def run_pinned(output, root, *args):
    import sys
    from _v3pin import manifest_signer_args

    driver = """
import runpy, sys
from pathlib import Path
ca = Path(sys.argv.pop(1)).read_text()
sys.argv.pop(0)
ns = runpy.run_path(sys.argv[0])
ns['KNOWN_TSA_ROOT_CERTS'].append(ca)
ns['_PA_KNOWN_TSA_ROOT_CERTS'].append(ca)
sys.exit(ns['_v3_run'](ns['main'], ('--allow-unanchored',), True))
"""
    return subprocess.run(
        [sys.executable, "-I", "-c", driver, str(root), str(output / "verify_offline.py"),
         *manifest_signer_args(output), *args], text=True, capture_output=True, timeout=30)
