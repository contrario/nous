from pathlib import Path
from types import ModuleType

from conformance_verifier import loads


def load_fragment(name: str) -> ModuleType:
    if name not in {"rekor_check", "tb_check"}:
        raise ValueError(name)
    path = Path(__file__).resolve().parents[1] / (name + ".py")
    module = ModuleType(name)
    module.__file__ = str(path)
    module.__dict__["loads"] = loads
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module
