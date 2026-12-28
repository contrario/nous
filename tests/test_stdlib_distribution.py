from pathlib import Path
import tomllib

import stdlib_manager as manager


def test_stdlib_package_data():
    root = Path(__file__).resolve().parents[1]
    config = tomllib.loads((root / "pyproject.toml").read_text())["tool"]["setuptools"]
    for name in manager.STDLIB_PACKAGES:
        assert f"stdlib.{name}" in config["packages"]
    assert set(config["package-data"]["*"]) == {"main.nous", "nous.toml"}


def test_install_stdlib(tmp_path, monkeypatch):
    monkeypatch.setattr(manager, "PACKAGES_DIR", tmp_path)
    assert sorted(manager.install_stdlib()) == sorted(manager.STDLIB_PACKAGES)
    for name in manager.STDLIB_PACKAGES:
        assert manager.get_package_entry(name) == tmp_path / name / "main.nous"
