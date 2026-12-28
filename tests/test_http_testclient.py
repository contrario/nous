import subprocess
import sys
from pathlib import Path


def test_testclient_import_without_warnings():
    result = subprocess.run(
        [sys.executable, "-B", "-W", "error", "-c",
         "from fastapi.testclient import TestClient"],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
