import json

import pytest

from nous_migrate_config import config_to_soul, migrate_directory, migrate_file
from parser import parse_nous


def identities(text):
    prefix = "    # nous-migration-v1 "
    return [json.loads(line[len(prefix):]) for line in text.splitlines()
            if line.startswith(prefix)]


@pytest.mark.parametrize("raw,normalized,tier", [
    ("ollama/gemma3-4b-opt", "gemma3-4b-opt", "Tier1"),
    ("qwen3:8b-opt", "qwen3-8b-opt", "Tier1"),
    ("google/gemini-2.5-flash-lite", "gemini-2.5-flash-lite", "Tier2"),
])
def test_normalized_name_retains_source(raw, normalized, tier, capsys):
    text = config_to_soul({"model": raw}, "demo")
    assert identities(text) == [{"model": raw, "provider": None}]
    assert "Demo" in capsys.readouterr().err
    assert f"mind: {normalized} @ {tier}" in text
    assert len(parse_nous(text).souls) == 1
    assert not identities(config_to_soul({"model": normalized}, "demo"))


@pytest.mark.parametrize("provider", ["ollama", {"name": "ollama"}, {"provider": "ollama"}])
def test_explicit_provider(provider):
    text = config_to_soul({"provider": provider, "model": "gemma3-4b-opt"}, "demo")
    assert identities(text) == [{"model": "gemma3-4b-opt", "provider": "ollama"}]
    assert "mind: gemma3-4b-opt @ Tier3" in text


def test_nested_metadata_follows_selected_model(capsys):
    cfg = {"llm": {"primary": {"model": "org/test", "provider": "local",
                                "api_key": "PRIVATE"}}, "provider": "openrouter"}
    text = config_to_soul(cfg, "demo")
    assert identities(text) == [{"model": "org/test", "provider": "openrouter",
                                 "nested_providers": ["local"]}]
    assert "PRIVATE" not in text
    assert "review" in capsys.readouterr().err
    assert "mind: test @ Tier2" in text


@pytest.mark.parametrize("field,bad", [
    ("provider", "bad\nsoul Extra {}"), ("provider", {"api_key": "PRIVATE"}),
    ("model", "https://example.test/PRIVATE"), ("model", {"secret": "PRIVATE"}),
    ("model", "test\n# PRIVATE"), ("model", "test?key=PRIVATE"),
])
def test_unsafe_metadata_is_not_exported(field, bad, capsys):
    cfg = {"model": "test", "provider": "local", field: bad}
    text = config_to_soul(cfg, "demo")
    err = capsys.readouterr().err
    assert "omitted" in err
    assert "PRIVATE" not in text + err
    assert "Extra" not in text + err
    assert not identities(text)
    assert len(parse_nous(text).souls) == 1


def test_directory_and_single_file_agree(tmp_path):
    d = tmp_path / "demo" / "agents"
    d.mkdir(parents=True)
    a = d / "worker.toml"
    a.write_text('model = "org/a"\nprovider = "local"\n')
    (d / "worker.yaml").write_text('model: other/a\nprovider: openrouter\n')
    out = tmp_path / "out.nous"
    migrate_directory(d, out)
    text = out.read_text()
    assert identities(text) == identities(migrate_file(a)) + [
        {"model": "other/a", "provider": "openrouter"}]
    assert [s.name for s in parse_nous(text).souls] == ["Worker", "Worker_2"]
    assert migrate_file(a) in text


def test_recursive_yaml_model_is_omitted(tmp_path, capsys):
    source = tmp_path / "demo.yaml"
    source.write_text("model: &recursive {model: *recursive}\n")
    text = migrate_file(source)
    assert "mind: unknown @ Tier1" in text
    assert "omitted" in capsys.readouterr().err
    assert not identities(text)


def test_provider_fields_do_not_export_other_config_values():
    cfg = {"model": {"model": {"id": "ignored", "provider": "unselected"},
                     "primary": "org/selected"},
           "provider": {"name": "local", "token": "PRIVATE"}}
    text = config_to_soul(cfg, "demo")
    assert identities(text) == [{"model": "org/selected", "provider": "local"}]
    assert "PRIVATE" not in text and "unselected" not in text


@pytest.mark.parametrize("token", ["sk-proj-" + "A" * 28, "ghp_" + "X" * 36,
                                   "hf_" + "Z" * 34, "AKIA" + "B" * 16,
                                   "eyJheader.eyJpayload.signature"])
def test_sensitive_identifiers(token, capsys):
    for cfg in [{"model": token}, {"model": token + "/gpt-4o"},
                {"model": "org/" + token}, {"model": "test", "provider": token},
                {"llm": {"model": "test", "provider": {"name": token}}}]:
        text = config_to_soul(cfg, "demo")
        err = capsys.readouterr().err
        assert token not in text + err
        assert "omitted" in err and not identities(text)
        assert len(parse_nous(text).souls) == 1


@pytest.mark.parametrize("source", ["- item", "false", "42", "value", "null",
                                    "provider: [PRIVATE\nmodel: [", ""])
def test_invalid_document_skipped(tmp_path, source, capsys):
    path = tmp_path / "demo.yaml"
    path.write_text(source)
    assert migrate_file(path) is None
    err = capsys.readouterr().err
    assert err and "PRIVATE" not in err


def test_padded_model_preserves_mind():
    assert config_to_soul({"model": " gpt-4o "}, "demo") == config_to_soul(
        {"model": "gpt-4o"}, "demo")


def test_tool_settings_are_private(capsys):
    text = config_to_soul({"tools": [{"api_key": "PRIVATE"}]}, "demo")
    assert "PRIVATE" not in text + capsys.readouterr().err


def test_missing_model_has_no_invented_source(capsys):
    text = config_to_soul({"provider": "openai"}, "demo")
    assert not identities(text)
    assert "omitted" in capsys.readouterr().err


@pytest.mark.parametrize("word", ["password", "secret", "api-key", "access-token"])
def test_sensitive_word_preserves_model_without_comment(word, capsys):
    model = f"{word}-reset-llm"
    text = config_to_soul({"model": f"acme/{model}", "provider": "acme"}, "demo")
    err = capsys.readouterr().err
    assert parse_nous(text).souls[0].mind.model == model
    assert not identities(text)
    assert "Demo:" in err and "omitted" in err and model not in err


def test_private_entry_diagnostics(capsys):
    cfg = {"llm": {"primary": "PRIVATE?value"}, "tools": [None, "PRIVATE!", "valid"]}
    text = config_to_soul(cfg, "agent_x")
    err = capsys.readouterr().err
    assert "AgentX: invalid llm.primary" in err
    assert "AgentX: dropped tool #2" in err
    assert "PRIVATE" not in err + text
    assert "senses: [valid]" in text


def test_invalid_model_diagnostic_identifies_agent(capsys):
    config_to_soul({"model": "PRIVATE?value"}, "demo")
    err = capsys.readouterr().err
    assert "Demo: invalid model" in err and "PRIVATE" not in err


@pytest.mark.parametrize("token", ["github_pat_" + "Z" * 40, "AIza" + "A" * 35])
def test_token_namespace_still_replaced(token, capsys):
    text = config_to_soul({"model": token + "/test"}, "agent_x")
    err = capsys.readouterr().err
    assert "mind: unknown" in text and not identities(text)
    assert "AgentX: invalid model" in err
    assert token not in text + err


def test_word_only_in_namespace_is_not_recorded(capsys):
    text = config_to_soul({"model": "secret/demo"}, "worker")
    assert "mind: demo" in text and not identities(text)
    assert "Worker: model identity omitted" in capsys.readouterr().err


@pytest.mark.parametrize("raw,mind", [
    ("Helsinki-NLP/opus-mt-sk-en", "opus-mt-sk-en"),
    ("org/whisper-small-sk-v2", "whisper-small-sk-v2"),
    ("risk-sk-7b", "risk-sk-7b"),
])
def test_sk_inside_a_name_is_not_a_key(raw, mind, capsys):  # __s524_sk_name_v1__
    text = config_to_soul({"model": raw, "provider": "huggingface"}, "demo")
    assert parse_nous(text).souls[0].mind.model == mind
    assert identities(text) == [{"model": raw, "provider": "huggingface"}]
    assert "invalid" not in capsys.readouterr().err


@pytest.mark.parametrize("prefix", ["sk-", "sk_live_", "sk-proj-", "sk-ant-api03-",
                                    "sk-or-v1-", "org/sk-"])
def test_sk_keys_are_still_replaced(prefix, capsys):
    body = "aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0zA"
    text = config_to_soul({"model": prefix + body}, "demo")
    assert "mind: unknown" in text
    assert body not in text + capsys.readouterr().err
