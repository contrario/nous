from pathlib import Path

import pytest


@pytest.mark.parametrize("module", [
    "cli.py", "codegen.py", "hot_reload_engine.py", "mitosis_engine.py", "runtime.py",
])
def test_core_pyflakes(module):
    api = pytest.importorskip("pyflakes.api")
    path = Path(__file__).resolve().parents[1] / module
    assert api.checkPath(str(path)) == 0
