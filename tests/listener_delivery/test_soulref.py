import asyncio
import contextlib
import io
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
from codegen import undefined_name_gate_available
from .integration import HotReloadEngine, compile_pair


source = """world Demo { heartbeat = 1s }
message Notice { sender: SoulRef }
soul Sender {
    mind: local-ollama @ Tier1
    instinct { speak Notice(sender: self) }
    heal { on timeout => retry(1, exponential) }
}
"""
mitosis = """mitosis {
        trigger: queue_depth > 5
        max_clones: 2
        cooldown: 120s
        verify: true
    }
    """


class SoulReference(unittest.IsolatedAsyncioTestCase):
    async def parcel(self, text, clone=False):
        mod, _ = compile_pair(text)
        rt = mod.build_runtime()
        self.addAsyncCleanup(rt.sense_executor.close)
        if clone:
            child = rt._mitosis_engine._clone_factories["Sender"]("Sender_clone_2", None)
            await child.instinct()
        else:
            await rt._runners[0]._instinct()
        return await asyncio.wait_for(rt.channels.receive("Sender_Notice"), 1)

    async def test_declared_field(self):
        item = await self.parcel(source)
        self.assertEqual(item.model_dump(), {"sender": "Sender"})

    async def test_optional_field(self):
        item = await self.parcel(source.replace("SoulRef", "SoulRef?"))
        self.assertEqual(item.sender, "Sender")

    async def test_clone_uses_own_name_on_parent_route(self):
        text = source.replace("instinct", mitosis + "instinct")
        self.assertEqual((await self.parcel(text, True)).sender, "Sender_clone_2")

    async def test_memory_name_does_not_replace_identity(self):
        text = source.replace("instinct", 'memory { name: string = "alias" }\n    instinct')
        self.assertEqual((await self.parcel(text)).sender, "Sender")

    async def test_quoted_self_is_literal(self):
        text = source.replace("sender: self", 'sender: "self"')
        self.assertEqual((await self.parcel(text)).sender, "self")

    async def test_bound_reference(self):
        text = source.replace("speak Notice(sender: self)", "let who = self\n        speak Notice(sender: who)")
        self.assertEqual((await self.parcel(text)).sender, "Sender")

    async def test_bound_list(self):
        text = source.replace("SoulRef", "[SoulRef]").replace(
            "speak Notice(sender: self)", "let who = [self]\n        speak Notice(sender: who)"
        )
        self.assertEqual((await self.parcel(text)).sender, ["Sender"])

    async def test_unrelated_string_is_not_coerced(self):
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            await self.parcel(source.replace("SoulRef", "string"))

    async def test_inline_choice(self):
        text = source.replace("sender: self", 'sender: if 2 > 1 { self } else { "other" }')
        self.assertEqual((await self.parcel(text)).sender, "Sender")

    async def test_list_field(self):
        text = source.replace("SoulRef", "[SoulRef]").replace("sender: self", "sender: [self]")
        self.assertEqual((await self.parcel(text)).sender, ["Sender"])

    @unittest.skipUnless(undefined_name_gate_available(), "requires Pyflakes")
    async def test_reload_preserves_sender_identity(self):
        mod, _ = compile_pair(source.replace("sender: self", "sender: self.name"))
        rt = mod.build_runtime()
        self.addAsyncCleanup(rt.sense_executor.close)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "demo.nous"
            p.write_text(source)
            engine = HotReloadEngine(rt, p)
            await engine._reload()
        self.assertEqual(engine._reload_count, 1)
        await rt._runners[0]._instinct()
        item = await asyncio.wait_for(rt.channels.receive("Sender_Notice"), 1)
        self.assertEqual(item.sender, "Sender")


class HotRequirements(unittest.TestCase):
    def test_hot_start_requires_checker_before_writing(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "demo.nous"
            path.write_text(source)
            out = io.StringIO()
            with patch.dict(sys.modules, {"pyflakes": None, "pyflakes.api": None}), \
                    patch("tempfile.NamedTemporaryFile", side_effect=AssertionError("too late")), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(cli._run_hot_reload(path), 1)
            self.assertIn("nous-lang[hot]", out.getvalue())

    def test_install_extras(self):
        project = Path(__file__).resolve().parents[2] / "pyproject.toml"
        table = tomllib.loads(project.read_text())["project"]
        extras = table["optional-dependencies"]
        self.assertIn("pyflakes>=3.0.0", extras["hot"])
        self.assertTrue(any("hot" in dep for dep in extras["all"]))
        self.assertFalse(any("pyflakes" in dep for dep in table["dependencies"]))
