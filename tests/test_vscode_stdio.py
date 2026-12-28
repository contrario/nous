import asyncio
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "nous-vscode/server/nous_lsp.py"


async def exercise(tmp_path):
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-B", str(SERVER), cwd=tmp_path,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )

    async def send(method, params, number=None):
        data = {"jsonrpc": "2.0", "method": method, "params": params}
        if number is not None:
            data["id"] = number
        body = json.dumps(data).encode()
        process.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        await process.stdin.drain()

    async def receive(number=None):
        while True:
            header = await process.stdout.readuntil(b"\r\n\r\n")
            size = next(int(line.split(b":", 1)[1]) for line in header.splitlines()
                        if line.lower().startswith(b"content-length:"))
            message = json.loads(await process.stdout.readexactly(size))
            if message.get("method") in ("window/logMessage", "window/showMessage"):
                continue
            assert "error" not in message, message
            if number is not None:
                assert message["id"] == number
                return message["result"]
            assert message["method"] == "textDocument/publishDiagnostics"
            assert message["params"]["uri"] == uri
            return message["params"]["diagnostics"]

    uri = (tmp_path / "example.nous").as_uri()
    doc = {"uri": uri}
    source = (ROOT / "cross_world_test.nous").read_text(encoding="utf-8")
    line = next(i for i, s in enumerate(source.splitlines()) if s.startswith("soul Watcher"))
    cursor = {"textDocument": doc, "position": {"line": line, "character": 6}}
    try:
        await send("initialize", {"processId": None, "rootUri": tmp_path.as_uri(),
                                  "capabilities": {}}, 1)
        capabilities = (await receive(1))["capabilities"]
        assert capabilities["textDocumentSync"]["change"] == 2
        await send("initialized", {})
        await send("textDocument/didOpen", {"textDocument": dict(
            doc, languageId="nous", text=source, version=1)})
        assert not await receive()
        await send("textDocument/hover", cursor, 2)
        assert "deepseek-r1" in (await receive(2))["contents"]["value"]
        await send("textDocument/definition", cursor, 3)
        assert (await receive(3))[0]["range"]["start"]["line"] == line
        await send("textDocument/didChange", {
            "textDocument": dict(doc, version=2),
            "contentChanges": [{"range": {"start": {"line": line, "character": 5},
                                          "end": {"line": line, "character": 12}},
                                "text": "Monitor"}]})
        assert not await receive()
        await send("textDocument/completion", cursor, 4)
        labels = {item["label"] for item in (await receive(4))["items"]}
        assert {"Monitor", "Alert"} <= labels and "Watcher" not in labels
        await send("textDocument/didChange", {
            "textDocument": dict(doc, version=3),
            "contentChanges": [{"text": source + "\n}"}]})
        assert (await receive())[0]["source"] == "nous-parser"
        await send("textDocument/hover", cursor, 5)
        assert await receive(5) is None
        await send("textDocument/didChange", {
            "textDocument": dict(doc, version=4),
            "contentChanges": [{"text": (ROOT / "test_distributed.nous").read_text()}]})
        assert any("[S003]" in d["message"] for d in await receive())
        await send("textDocument/didSave", {"textDocument": doc})
        assert any("[S003]" in d["message"] for d in await receive())
        await send("textDocument/didClose", {"textDocument": doc})
        assert await receive() == []
        await send("textDocument/definition", cursor, 7)
        assert await receive(7) == []
        await send("shutdown", None, 6)
        assert await receive(6) is None
        await send("exit", None)
        assert await process.wait() == 0
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()


def test_vscode_stdio(tmp_path):
    pytest.importorskip("pygls")
    asyncio.run(asyncio.wait_for(exercise(tmp_path), 25))
