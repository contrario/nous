import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.offline


def isolated(tmp_path, source):
    env = {k: v for k, v in os.environ.items() if not k.startswith("NOUS_")}
    env["HOME"] = str(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-c",
         "import sys\nsys.path.insert(0, sys.argv[1])\n" + textwrap.dedent(source), str(ROOT)],
        cwd=tmp_path, env=env, text=True, capture_output=True, timeout=30)
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("first", ["nous_api_server", "nous_api"])
def test_same_application_in_either_order(tmp_path, first):
    pytest.importorskip("fastapi")
    pytest.importorskip("slowapi")
    isolated(tmp_path, f"""
        import {first}
        import nous_api
        import nous_api_server
        from nous_api import app
        assert app is nous_api.app is nous_api_server.app
        assert nous_api._HTTP_SERVER_AVAILABLE is True
        scope = dict()
        exec("from nous_api import *", scope)
        assert scope["app"] is app
    """)


def test_models_do_not_load_server(tmp_path):
    isolated(tmp_path, """
        from nous_api import CompileRequest
        assert "nous_api_server" not in sys.modules
        assert "fastapi" not in sys.modules
    """)


@pytest.mark.parametrize("missing", ["fastapi", "slowapi"])
def test_library_without_server_extras(tmp_path, missing):
    isolated(tmp_path, f"""
        sys.modules[{missing!r}] = None
        import nous_api
        assert nous_api.CompileRequest
        assert not hasattr(nous_api, "app")
        assert nous_api._HTTP_SERVER_AVAILABLE is False
        scope = dict()
        exec("from nous_api import *", scope)
        assert "app" not in scope and scope["CompileRequest"] is nous_api.CompileRequest
    """)


def test_debugger_without_readline(tmp_path):
    isolated(tmp_path, """
        sys.modules["readline"] = None
        from debugger import NousDebugger
        from ast_nodes import NousProgram
        import builtins
        builtins.input = lambda prompt: "s"
        assert NousDebugger(NousProgram())._prompt() is True
    """)


def test_migration_shim_preserves_names(tmp_path):
    isolated(tmp_path, """
        import migrate
        import nous_migrate_config
        expected = {name for name in vars(nous_migrate_config) if not name.startswith("_")}
        scope = {}
        exec("from migrate import *", scope)
        assert set(scope) - {"__builtins__"} == expected
        for name in expected:
            assert scope[name] is getattr(nous_migrate_config, name) is getattr(migrate, name)
    """)
