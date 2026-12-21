"""
The seven entries re-read on 2026-12-21 (docs/ONE_PRICE_SOURCE_DESIGN.md
section 27, D520-5). __s520_d7_reread_test_v1__

The subject is the age and the lifecycle of the shipped prices, so the
shipped table is read directly and every date is fixed: the verdict does
not depend on the day the suite runs.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from pricing import PricingTable, get_price_for_smt, load_pricing

SHIPPED: Path = Path(__file__).resolve().parent.parent / "pricing" / "defaults.toml"
LAST_FRESH_DAY: date = date(2027, 3, 21)
FIRST_REFUSAL_DAY: date = date(2027, 3, 22)
READ_DAY: str = "2026-12-21"
REMOVED_AFTER: dict[str, date] = {"gpt-5-mini": date(2026, 12, 11), "gpt-4o-mini": date(2027, 1, 14)}
DEEPSEEK_SOURCE: str = "https://api-docs.deepseek.com/quick_start/pricing/"
GEMINI_SOURCE: str = "https://aistudio.google.com/docs/pricing"
REREAD: dict[str, str] = {
    "claude-opus-4-7": "dec9fafba9dbdd449a8b6595cb1e788d11aad01f88951b155ce415f584b4da80",
    "claude-sonnet-4-6": "dec9fafba9dbdd449a8b6595cb1e788d11aad01f88951b155ce415f584b4da80",
    "claude-haiku-4-5": "dec9fafba9dbdd449a8b6595cb1e788d11aad01f88951b155ce415f584b4da80",
    "deepseek-flash": "6e125bc1b2492bb43c6b0457339500964e2023c845b162962ebf1f3cd6b201f3",
    "gpt-5-2": "989a130e835d578177551c3cad14b97d1294fa60763c2d98fb02d67d06ddac86",
    "gpt-4o-mini": "989a130e835d578177551c3cad14b97d1294fa60763c2d98fb02d67d06ddac86",
    "gemini-3-1-pro": "c0866e9257fed36f8dbc1bfbaaefbd4a81c46d0194304b92fe1843b653d5dde8",
}
DATED: list[str] = sorted(m for m in REREAD if m not in REMOVED_AFTER)


def _table() -> PricingTable:
    return load_pricing(SHIPPED)


@pytest.mark.parametrize("model", DATED)
def test_reread_entry_prices_on_its_last_fresh_day(model: str) -> None:
    canonical, _ = get_price_for_smt(_table(), model, today=LAST_FRESH_DAY)
    assert canonical == model


@pytest.mark.parametrize("model", DATED)
def test_reread_entry_refuses_the_day_after(model: str) -> None:
    with pytest.raises(ValueError, match=r"pricing too old for --smt: verified 91 days ago;"):
        get_price_for_smt(_table(), model, today=FIRST_REFUSAL_DAY)


@pytest.mark.parametrize("model", sorted(REMOVED_AFTER))
def test_removed_entry_refuses_the_day_after_its_removal(model: str) -> None:
    day = REMOVED_AFTER[model] + timedelta(days=1)
    gone = REMOVED_AFTER[model].isoformat()
    with pytest.raises(ValueError, match=re.escape(f"model '{model}' cannot be used: removed on {gone}")):
        get_price_for_smt(_table(), model, today=day)


@pytest.mark.parametrize("model", sorted(REMOVED_AFTER))
def test_removed_entry_prices_on_its_removal_day_invariant(model: str) -> None:
    canonical, _ = get_price_for_smt(_table(), model, today=REMOVED_AFTER[model])
    assert canonical == model


def test_deepseek_flash_source_url_has_its_trailing_slash() -> None:
    assert _table().models["deepseek-flash"].source_url == DEEPSEEK_SOURCE


def test_gemini_source_url_is_the_address_that_answered() -> None:
    assert _table().models["gemini-3-1-pro"].source_url == GEMINI_SOURCE


@pytest.mark.parametrize("model", sorted(REREAD))
def test_reread_entry_notes_name_the_stored_page(model: str) -> None:
    notes = _table().models[model].notes or ""
    names_sha = REREAD[model] in notes
    names_day = f"fetched on Server A {READ_DAY}" in notes
    assert names_sha, f"{model} notes do not name sha256 {REREAD[model]}"
    assert names_day, f"{model} notes do not name the read of {READ_DAY}"
