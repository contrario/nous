import pytest

from bridge import TIER_MAP
from nous_migrate_config import config_to_soul, detect_tier, migrate_directory
from parser import parse_nous


@pytest.mark.parametrize("model,provider,tier", [
    ("gpt-4o", "ollama", "Tier0B"),
    ("deepseek-r1", "local", "Tier1"),
    ("gemini-2.5-flash-lite", "ollama", "Tier2"),
    ("custom", "openrouter", "Tier2"),
    ("llama-3.3-70b-versatile", "groq", "Tier1"),
    ("custom", {"provider": "notopenai"}, "Tier0B"),
    ("custom", {"name": "PRIVATE"}, "Tier1"),
])
def test_route_conflict_preserves_output(model, provider, tier, capsys):
    cfg = {"model": model, "provider": provider}
    text = config_to_soul(cfg, "demo")
    err = capsys.readouterr().err
    assert "Demo: review tier" in err and "provider-mismatch" in err
    assert f"{tier} -> {TIER_MAP[tier]['provider']}" in err
    assert "PRIVATE" not in err
    assert detect_tier(cfg) == parse_nous(text).souls[0].mind.tier.value == tier


@pytest.mark.parametrize("model,expected", [
    ("gemma3-4b-opt", "Tier3"),
    ("ollama/gemma3-4b-opt", "Tier3"),
    ("claude-haiku-4-5-20251001", "Tier0A"),
    ("llama-3.3-70b-versatile", "Groq"),
])
def test_bridge_examples_are_advisory(model, expected, capsys):
    text = config_to_soul({"model": model}, "worker")
    assert f"example-tier={expected}" in capsys.readouterr().err
    assert "@ Tier1" in text


@pytest.mark.parametrize("model", ["gemma3-4b", "qwen3-8b-opt", "custom"])
def test_unconfirmed_default(model, capsys):
    config_to_soul({"model": model}, "worker")
    assert "provider-unconfirmed" in capsys.readouterr().err


@pytest.mark.parametrize("cfg", [
    {"model": "gpt-4o-mini"},
    {"model": "gemma3-4b-opt", "provider": {"name": "OLLAMA"}},
    {"model": "deepseek-r1", "provider": "OpenRouter"},
    {"model": "claude-haiku-4-5-20251001", "provider": "anthropic"},
])
def test_matching_route(cfg, capsys):
    config_to_soul(cfg, "worker")
    assert not capsys.readouterr().err


def test_nested_conflict(capsys):
    config_to_soul({"provider": "openai", "llm": {"model": "gpt-4o",
                    "provider": "ollama"}}, "worker")
    err = capsys.readouterr().err
    assert "provider-conflict" in err and "provider-mismatch" in err


def test_unsafe_provider(capsys):
    config_to_soul({"provider": "PRIVATE\nextra", "model": "custom"}, "worker")
    err = capsys.readouterr().err
    assert "identity-omitted" in err and "PRIVATE" not in err


def test_directory_warns_for_renamed_soul(tmp_path, capsys):
    (tmp_path / "demo.toml").write_text('model = "gpt-4o"\n')
    (tmp_path / "demo.yaml").write_text("model: gpt-4o\nprovider: ollama\n")
    output = tmp_path / "result.nous"
    migrate_directory(tmp_path, output)
    err = capsys.readouterr().err
    assert "Demo_2: review tier" in err and err.count("review tier") == 1
    assert "review tier" not in output.read_text()


@pytest.mark.parametrize("nested", [False, True])
def test_conflicting_aliases_are_reported_without_echo(nested, capsys):
    source = {"model": "gpt-4o", "provider": {"name": "openai", "provider": "PRIVATE"}}
    cfg = {"llm": source} if nested else source
    text = config_to_soul(cfg, "demo")
    err = capsys.readouterr().err
    assert "provider-conflict" in err
    assert "PRIVATE" not in text + err
    assert "mind: gpt-4o @ Tier0B" in text


def test_standalone_conversion_without_bridge(monkeypatch, capsys):
    import sys
    monkeypatch.setitem(sys.modules, "bridge", None)
    text = config_to_soul({"model": "org/test"}, "demo")
    assert "mind: test @ Tier1" in text
    assert "tier-review-unavailable" in capsys.readouterr().err
