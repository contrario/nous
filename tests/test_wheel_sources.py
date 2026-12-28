from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts import release
from stdlib_manager import STDLIB_PACKAGES


def contents():
    root = Path(__file__).resolve().parents[1]
    paths = list((root / "templates").glob("*.nous"))
    paths.extend(root / "stdlib" / name / file for name in STDLIB_PACKAGES
                 for file in ("main.nous", "nous.toml"))
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in paths}


def check(tmp_path, entries):
    path = tmp_path / "test.whl"
    with ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    with ZipFile(path) as archive:
        release._check_wheel_sources(archive)


def test_separate_inventory(tmp_path):
    entries = contents()
    assert len(entries) == 22
    check(tmp_path, entries)


@pytest.mark.parametrize("name", [
    "templates/customer_service.nous",
    "stdlib/logger/main.nous",
    "stdlib/watcher/nous.toml",
])
@pytest.mark.parametrize("operation", ["remove", "rename", "change"])
def test_wheel_source_drift(tmp_path, name, operation):
    entries = contents()
    data = entries.pop(name)
    if operation == "rename":
        entries["other/" + name] = data
    elif operation == "change":
        entries[name] = data + b"\n"
    with pytest.raises(release.ReleaseError):
        check(tmp_path, entries)


@pytest.mark.parametrize("path", ["extra.nous", "stdlib/extra/nous.toml"])
def test_extra_wheel_input(tmp_path, path):
    with pytest.raises(release.ReleaseError):
        check(tmp_path, {**contents(), path: b"extra"})


def test_duplicate_wheel_input(tmp_path):
    path = tmp_path / "test.whl"
    with ZipFile(path, "w") as archive:
        for name, data in contents().items():
            archive.writestr(name, data)
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr("stdlib/logger/main.nous", b"duplicate")
    with ZipFile(path) as archive, pytest.raises(release.ReleaseError):
        release._check_wheel_sources(archive)
