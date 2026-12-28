import asyncio
import subprocess
import sys
from pathlib import Path

import httpx
import pytest


def test_server_import_without_warnings():
    result = subprocess.run(
        [sys.executable, "-B", "-W", "error", "-c", "import nous_api_server"],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(("root", "path", "prefix"), [
    ("", "", "/api"),
    ("", "/api", "/api"),
    ("/api", "/api", "/api"),
    ("/gateway/nous", "/gateway/nous", "/gateway/nous"),
])
def test_api_routes_and_documentation(root, path, prefix):
    from nous_api_server import app

    async def check():
        transport = httpx.ASGITransport(app=app, root_path=root)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(path + "/v1/health")
            assert response.status_code == 200
            assert response.json()["status"] == "ok"
            docs = await client.get(path + "/docs")
            assert docs.status_code == 200
            assert prefix + "/openapi.json" in docs.text
            schema = await client.get(path + "/openapi.json")
            assert schema.status_code == 200
            assert "/v1/health" in schema.json()["paths"]
            assert {"url": prefix} in schema.json()["servers"]

    asyncio.run(check())
