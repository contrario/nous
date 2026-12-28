# __c2_live_gate_v1__ live tests (real TSA) run only with --run-live.
import pytest as _pytest


def pytest_addoption(parser):
    parser.addoption(
        "--run-live", action="store_true", default=False,
        help="run tests marked @pytest.mark.live (real network / TSA calls)",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-live"):
        return
    skip_live = _pytest.mark.skip(reason="live test; pass --run-live to run")
    for item in items:
        # __s485_live_marker_only_v1__ the marker, not item.keywords: those hold every
        # node's name, a directory's too, so a checkout in a directory
        # named live skipped the whole suite (FG-S481-I).
        if item.get_closest_marker("live") is not None:
            item.add_marker(skip_live)


# __s371_a2_dated_fixture_v1__ opt-in, not autouse: a dated copy of the shipped
# price table in an isolated HOME (docs/ONE_PRICE_SOURCE_DESIGN.md 23, D2).
from pathlib import Path as _Path


@_pytest.fixture
def dated_shipped_prices(tmp_path_factory: _pytest.TempPathFactory,
                         monkeypatch: _pytest.MonkeyPatch) -> _Path:
    import dated_prices
    return dated_prices.use_dated_shipped_prices(
        tmp_path_factory.mktemp("dated_prices"), monkeypatch)



@_pytest.fixture
def reject_generated_module(monkeypatch):
    from pathlib import Path

    original = Path.write_text

    def reject_module(path, *args, **kwargs):
        if path.suffix == ".py":
            _pytest.fail(f"unexpected generated file {path}")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", reject_module)
