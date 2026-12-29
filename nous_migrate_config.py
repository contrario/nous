"""
NOUS Migration — Μετανάστευση (Metanasteysi)
==============================================
Converts existing Noosphere YAML/TOML agent configs to .nous soul definitions.
Read-only: never modifies original files.

Usage:
    python3 migrate.py /opt/aetherlang_agents/agents/
    python3 migrate.py /opt/aetherlang_agents/agents/greek_tax_advisor.yaml
"""
from __future__ import annotations

import json as _json
import os as _os
import re
import sys
import tempfile as _tempfile
from decimal import Decimal as _Decimal
from pathlib import Path
from typing import Any, Optional

# __pkg001_s475_names_v1__ A value written into .nous source as a name
# must match the grammar's NAME (nous.lark) or, for the model, its
# model_name; any other value is skipped or replaced and said on stderr,
# never written (PKG001: YAML values reached the program unescaped).
_NAME_RX = r"[a-zA-Z_\u0370-\u03FF][a-zA-Z0-9_\u0370-\u03FF]*"
_NAME = re.compile(_NAME_RX)
_MODEL = re.compile(_NAME_RX + r"(?:-(?:[0-9]+[.][0-9]+|[0-9]+(?:" + _NAME_RX + r")?|"
                    + _NAME_RX + r"))*")


def _is_name(value: Any) -> bool:
    return isinstance(value, str) and _NAME.fullmatch(value) is not None


def _warn(msg: str) -> None:
    print("nous migrate: " + msg, file=sys.stderr)


class MigrationRefused(ValueError):
    """Nothing was written; the message holds no value of the source."""


def check_program(text: str, souls: list[str]) -> None:
    """Refuse a text that NOUS would not accept, or that declares other
    souls than these.  # __s524_migrate_gate_v1__"""
    from parser import parse_nous
    from validator import validate_program
    try:
        program = parse_nous(text)
    except Exception as exc:
        raise MigrationRefused(
            f"the result does not parse ({type(exc).__name__}); nothing written") from None
    if [s.name for s in program.souls] != souls:
        raise MigrationRefused("the result declares other souls than the source; nothing written")
    errors = validate_program(program).errors
    if errors:
        codes = ", ".join(sorted({e.code for e in errors}))
        raise MigrationRefused(f"the result does not validate ({codes}); nothing written")


def write_program(path: Path, text: str, *, force: bool = False,
                  source: Optional[Path] = None) -> None:
    """Write a new file; replace an existing one only with force, and the
    source never.  # __s524_migrate_write_v1__"""
    path = Path(path)
    if source is not None and path.exists() and path.samefile(source):
        raise MigrationRefused("the output is the source; nothing written")
    if not force:
        try:
            with open(path, "x", encoding="utf-8") as f:
                f.write(text)
        except FileExistsError:
            raise MigrationRefused(
                f"{path} exists; nothing written (--force replaces it)") from None
        return
    path = path.resolve()
    fd, tmp = _tempfile.mkstemp(dir=path.parent, prefix=".nous-migrate-")
    try:
        with _os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        umask = _os.umask(0)
        _os.umask(umask)
        _os.chmod(tmp, path.stat().st_mode & 0o777 if path.exists() else 0o666 & ~umask)
        _os.replace(tmp, path)
    except BaseException:
        _os.unlink(tmp)
        raise


def _load_yaml(path: Path) -> Any:
    import yaml
    with open(path) as f:
        return yaml.safe_load(f)


def _load_toml(path: Path) -> dict:
    try:
        import tomllib
        with open(path, "rb") as f:
            return tomllib.load(f)
    except ImportError:
        import tomli
        with open(path, "rb") as f:
            return tomli.load(f)


def load_agent_config(path: Path) -> Optional[dict]:
    try:
        if path.suffix in (".yaml", ".yml"):
            config = _load_yaml(path)
        elif path.suffix == ".toml":
            config = _load_toml(path)
        else:
            return None
        if isinstance(config, dict):
            return config
        _warn(f"skipped {path.name}: expected a mapping")
    except Exception as exc:
        _warn(f"could not load {path.name} ({type(exc).__name__})")
    return None


def detect_tier(config: dict) -> str:
    model_raw = config.get("model", config.get("llm", ""))
    model = _extract_model_string(model_raw).lower()
    provider = str(_provider_name(config.get("provider", ""))).lower()

    if "claude" in model and "anthropic" in provider:
        return "Tier0A"
    if "gpt" in model or "openai" in provider:
        return "Tier0B"
    if "deepseek" in model or "mimo" in model:
        return "Tier1"
    if "gemini" in model and ("free" in provider or "lite" in model):
        return "Tier2"
    if "ollama" in provider or "local" in provider:
        return "Tier3"
    if "free" in provider or "openrouter" in provider:
        return "Tier2"
    return "Tier1"


def _provider_name(value: Any) -> Any:
    if isinstance(value, dict):
        return value.get("name", value.get("provider"))
    return value


def _model_source(value: Any, path: list[str] | None = None) -> tuple[Any, list[Any]]:
    providers = []
    keys = ("model", "primary", "name", "id")
    seen: set[int] = set()
    while isinstance(value, dict):
        if id(value) in seen:
            return None, providers
        seen.add(id(value))
        if "provider" in value:
            providers.append(value["provider"])
        choices = [k for k in keys if k in value]
        if not choices:
            return None, providers
        key = next((k for k in choices if isinstance(value[k], str)), choices[0])
        if path is not None:
            path.append(key)
        value = value[key]
    return value.strip(" ") if isinstance(value, str) else value, providers


def _extract_model_string(val: Any) -> str:
    raw, _ = _model_source(val)
    return raw if isinstance(raw, str) else "unknown"


_SOURCE_MODEL = re.compile(r"[A-Za-z0-9_\u0370-\u03FF][A-Za-z0-9_.:/+\u0370-\u03FF-]{0,255}")
_PROVIDER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}")


# __s524_sk_name_v1__ sk is Slovak too: a key has a run of 16 after it.
_CREDENTIAL = re.compile(
    r"(?:^|[./:+_-])(?:sk[-_][\w-]*?[A-Za-z0-9]{16}|gh[pousr]_|github_pat_|hf_|xox[baprs]-|"
    r"glpat-|AIza[\w-]{30}|(?:AKIA|ASIA)[A-Z0-9]{16}|eyJ[\w-]+\.eyJ[\w-]+\.[\w-]+)",
    re.ASCII | re.IGNORECASE,
)
_SENSITIVE_WORD = re.compile(
    r"(?:^|[./:+_-])(?:api[_-]?key|password|secret|access[_-]?token)(?=$|[./:+_-])",
    re.ASCII | re.IGNORECASE,
)


def _safe_model(raw: Any) -> bool:
    return (isinstance(raw, str) and bool(_SOURCE_MODEL.fullmatch(raw))
            and "//" not in raw and not _CREDENTIAL.search(raw))


def _review_tier(name: str, tier: str, raw: str, model: str,
                 providers: list[str], nested: bool, alias_conflict: bool) -> None:
    try:
        from bridge import TIER_MAP
    except ModuleNotFoundError:
        _warn(f"{name}: review tier {tier} (tier-review-unavailable)")
        return

    route = TIER_MAP[tier]["provider"]
    declared = {value.lower() for value in providers}
    examples = sorted(key for key, entry in TIER_MAP.items()
                      if raw in entry["models"] or model in entry["models"])
    reasons = []
    if alias_conflict or len(declared) > 1:
        reasons.append("provider-conflict")
    if declared - {route}:
        reasons.append("provider-mismatch")
    if examples and tier not in examples:
        reasons.append("example-tier=" + ",".join(examples))
    if not declared and not examples:
        reasons.append("provider-unconfirmed")
    if raw != model:
        reasons.append("normalized-model")
    if nested:
        reasons.append("nested-provider")
    if reasons:
        _warn(f"{name}: review tier {tier} -> {route} ({', '.join(reasons)})")


def _conflicting_aliases(value: Any) -> bool:
    if not isinstance(value, dict) or "name" not in value or "provider" not in value:
        return False
    name, alias = value["name"], value["provider"]
    return not (isinstance(name, str) and isinstance(alias, str)
                and name.lower() == alias.lower())


def _identity_note(config: dict, name: str, model: str, tier: str) -> str | None:
    raw, sources = _model_source(config.get("model", config.get("llm")))
    nested = [_provider_name(source) for source in sources]
    provider = _provider_name(config.get("provider"))
    providers = nested + ([provider] if "provider" in config else [])
    if not _safe_model(raw) or _SENSITIVE_WORD.search(raw) or any(
        not isinstance(v, str) or not _PROVIDER.fullmatch(v) or _CREDENTIAL.search(v)
        or _SENSITIVE_WORD.search(v) for v in providers
    ):
        _warn(f"{name}: model identity omitted, review tier {tier} (identity-omitted)")
        return None
    conflict = (_conflicting_aliases(config.get("provider"))
                or any(_conflicting_aliases(source) for source in sources))
    _review_tier(name, tier, raw, model, providers, bool(nested), conflict)
    if raw == model and not providers:
        return None
    identity: dict[str, Any] = {"model": raw, "provider": provider}
    if nested:
        identity["nested_providers"] = nested
    return "    # nous-migration-v1 " + _json.dumps(identity, sort_keys=True, ensure_ascii=True)


def _writable_model(model: str) -> bool:
    return _MODEL.fullmatch(model) is not None and not _CREDENTIAL.search(model)


def _sanitize_model_name(raw: str) -> str:
    raw = raw.strip()
    for ch in ("'", '"', "{", "}", "[", "]", ","):
        raw = raw.replace(ch, "")
    raw = raw.split("/")[-1]
    raw = raw.strip()
    parts = raw.split("-")
    clean = []
    for p in parts:
        p = p.strip().replace(":", "-")
        if not p:
            continue
        if p[0].isalpha() or (clean and p[0].isdigit()):
            clean.append(p)
    return "-".join(clean) if clean else "unknown"


def detect_model_name(config: dict) -> str:
    return _detect_model_name(config, "")


def _detect_model_name(config: dict, prefix: str) -> str:
    model_raw = config.get("model", config.get("llm", "unknown"))
    path = ["model" if "model" in config else "llm"]
    model_str, _ = _model_source(model_raw, path)
    field = ".".join(path)
    if not _safe_model(model_str):
        _warn(f"{prefix}invalid {field} identifier, wrote unknown")
        return "unknown"
    model = _sanitize_model_name(model_str)
    if not _writable_model(model):
        _warn(f"{prefix}invalid {field} for NOUS, wrote unknown")
        return "unknown"
    return model


def extract_tools(config: dict) -> list[str]:
    return [tool for _, tool in _tool_entries(config) if isinstance(tool, str)]


def _tool_entries(config: dict):
    tools = config.get("tools", [])
    if isinstance(tools, list):
        for index, tool in enumerate(tools, 1):
            if isinstance(tool, dict):
                yield index, tool.get("name", tool.get("id", ""))
            else:
                yield index, tool


_AGENT_KEYS = {"role", "goal", "backstory", "llm", "model"}
_CARRIED = {"agent_id", "model", "tools", "provider", "temperature", "max_tokens"}
_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,63}")


def _many_agents(config: dict) -> bool:
    """One file that holds several agents, as CrewAI's agents.yaml does."""
    if "model" in config or "llm" in config:
        return False
    group = config.get("agents", config)
    entries = list(group.values()) if isinstance(group, dict) else group
    return (isinstance(entries, list) and bool(entries)
            and all(isinstance(e, dict) and _AGENT_KEYS & e.keys() for e in entries))


def _unmapped(config: dict) -> list[str]:
    """The top-level keys that reach neither the program nor a warning of
    their own, by name; a name that could hold a value is only counted."""
    carried = _CARRIED | (set() if "model" in config else {"llm"})
    if "temperature" not in config:
        carried.add("temperature_default")
    names, more = [], 0
    for key, value in config.items():
        if key in carried:
            continue
        if key == "_genesis" and isinstance(value, dict) and set(value) == {"genome_version"}:
            key = "_genesis.genome_version"
        elif not (isinstance(key, str) and _KEY.fullmatch(key)) or _CREDENTIAL.search(key):
            more += 1
            continue
        names.append(key)
    return names + ([f"{more} more"] if more else [])


def _plain(value: Any) -> str:
    """A number without an exponent; the grammar has none."""
    return format(_Decimal(repr(value)), "f")


def _number(name: str, config: dict, keys: tuple[str, ...], default: Any,
            low: float, high: float, span: tuple[Any, Any], whole: bool) -> str:
    """A dna gene. A usable value is kept and the range opened to hold it;
    any other gives the default. Both are said."""
    key = next((k for k in keys if k in config), None)
    value = default if key is None else config[key]
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not low <= value <= high  # a nan is in no range
            or (whole and value != int(value))):
        _warn(f"{name}: {key} is not a usable number, wrote {default}")
        value = default
    if whole:
        value = int(value)
    bottom, top = min(span[0], value), max(span[1], value)
    if (bottom, top) != span:
        _warn(f"{name}: {key} is outside {span[0]} to {span[1]}, the gene's range was opened to hold it")
    text = [_plain(v) for v in (value, bottom, top)]
    return f"{text[0]} ~ [{text[1]}, {text[2]}]"


def config_to_soul(config: dict, agent_id: str, *, used: set[str] | None = None) -> str:
    name = _to_pascal(str(agent_id))
    if not _is_name(name):
        raise ValueError("agent_id is not a NOUS name")
    if used is not None:
        base = name
        index = 1
        while name.casefold() in used:
            index += 1
            name = f"{base}_{index}"
        if index > 1:
            _warn(f"duplicate soul {base} from {agent_id!r} renamed to {name}")
        used.add(name.casefold())
    model = _detect_model_name(config, f"{name}: ")
    tier = detect_tier(config)
    tools = []
    listed = config.get("tools")
    if listed is not None and not isinstance(listed, list):
        _warn(f"{name}: tools is not a list, dropped")
    for index, t in _tool_entries(config):
        if _is_name(t):
            tools.append(t)
            if isinstance(listed[index - 1], dict) and len(listed[index - 1]) > 1:
                _warn(f"{name}: tool #{index}: only its name was migrated")
        else:
            _warn(f"{name}: dropped tool #{index}: not a NOUS name")
    temperature = _number(name, config, ("temperature", "temperature_default"),
                          0.1, 0, 2, (0.0, 1.0), False)
    max_tokens = _number(name, config, ("max_tokens",), 1500, 1, 10**9, (500, 8000), True)
    omitted = _unmapped(config)
    if omitted:
        _warn(f"{name}: not migrated: {', '.join(omitted)}")

    lines = []
    lines.append(f"soul {name} {{")
    note = _identity_note(config, name, model, tier)
    if note:
        lines.append(note)
    lines.append(f"    mind: {model} @ {tier}")

    if tools:
        tool_str = ", ".join(tools)
        lines.append(f"    senses: [{tool_str}]")

    lines.append("")
    lines.append("    memory {")
    lines.append("        query_count: int = 0")
    lines.append("        last_result: string = \"\"")
    lines.append("    }")

    lines.append("")
    lines.append("    instinct {")
    lines.append("        # migrated from YAML — implement instinct logic")
    lines.append("        remember query_count += 1")
    lines.append("    }")

    lines.append("")
    lines.append("    dna {")
    lines.append(f"        temperature: {temperature}")
    lines.append(f"        max_tokens: {max_tokens}")
    lines.append("    }")

    lines.append("")
    lines.append("    heal {")
    lines.append("        on timeout => retry(3, exponential)")
    lines.append("        on api_error => retry(2, exponential)")
    lines.append("        on budget_exceeded => hibernate until next_cycle")
    lines.append("    }")

    lines.append("}")
    return "\n".join(lines)


def migrate_file(path: Path, *, used: set[str] | None = None) -> Optional[str]:
    config = load_agent_config(path)
    if config is None:
        return None

    agent_id = config.get("agent_id", path.stem)
    try:
        if _many_agents(config):
            raise ValueError("it holds several agents; put each in a file of its own")
        return config_to_soul(config, agent_id, used=used)
    except ValueError as e:
        _warn("skipped %s: %s" % (path.name, e))
        return None


def _program(world: str, header: list[str], souls: list[str]) -> str:
    if not _is_name(world):
        _warn("world name %r is not a NOUS name; wrote Migrated" % (world,))
        world = "Migrated"
    lines = [f"# {world}.nous — " + header[0], *header[1:], "",
             f"world {world} {{",
             "    law CostCeiling = $0.50 per cycle",
             "    law MaxLatency = 90s",
             "    heartbeat = 5m",
             "}",
             ""]
    for soul in souls:
        lines += [soul, ""]
    text = "\n".join(lines)
    check_program(text, [soul.split(None, 2)[1] for soul in souls])
    return text


def migrate_single(path: Path, output_path: Optional[Path] = None, *,
                   force: bool = False) -> str:
    """One config as a whole program, checked before it is written."""
    soul = migrate_file(path)
    if soul is None:
        raise MigrationRefused(f"no agent read from {path.name}; nothing written")
    text = _program(_to_pascal(path.stem.replace(" ", "_")),
                    ["Auto-migrated from 1 YAML/TOML config", "# Generated by NOUS Migration Tool"],
                    [soul])
    if output_path is not None:
        write_program(output_path, text, force=force, source=path)
    return text


def migrate_directory(agents_dir: Path, output_path: Optional[Path] = None, *,
                      force: bool = False) -> str:
    configs = list(agents_dir.glob("*.yaml")) + list(agents_dir.glob("*.yml")) + list(agents_dir.glob("*.toml"))
    configs.sort(key=lambda p: (p.stem, p.name))

    if not configs:
        raise MigrationRefused(f"no agent configs in {agents_dir}; nothing written")

    souls: list[str] = []
    skipped: list[str] = []

    used: set[str] = set()
    for cfg_path in configs:
        soul = migrate_file(cfg_path, used=used)
        if soul:
            souls.append(soul)
        else:
            skipped.append(cfg_path.name)

    if not souls:
        raise MigrationRefused(f"no agent read from {agents_dir}; nothing written")
    world_name = _to_pascal(agents_dir.parent.name.replace(" ", "_"))
    source = str(agents_dir).replace("\r", " ").replace("\n", " ")
    result = _program(world_name, [f"Auto-migrated from {len(souls)} YAML/TOML configs",
                                   "# Generated by NOUS Migration Tool", f"# Source: {source}"], souls)
    if output_path:
        write_program(output_path, result, force=force)

    summary = [
        "═══ NOUS Migration Report ═══",
        f"Source:    {agents_dir}",
        f"Migrated: {len(souls)} agents → souls",
        f"Skipped:  {len(skipped)} ({', '.join(skipped[:5])}{'...' if len(skipped) > 5 else ''})",
        f"Output:   {output_path or 'stdout'}",
        f"Lines:    {len(result.splitlines())}",
    ]

    return "\n".join(summary) + "\n\n" + result


def _to_pascal(name: str) -> str:
    parts = name.replace("-", "_").split("_")
    return "".join(p.capitalize() for p in parts if p)


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 migrate.py <path-to-agents-dir-or-file> [-o output.nous] [--force]")
        return 1

    target = Path(sys.argv[1])
    output = None
    if "-o" in sys.argv:
        idx = sys.argv.index("-o")
        if idx + 1 < len(sys.argv):
            output = Path(sys.argv[idx + 1])

    if not target.exists():
        print(f"Not found: {target}")
        return 1
    return run(target, output, force="--force" in sys.argv)


def run(target: Path, output: Optional[Path] = None, *, force: bool = False) -> int:
    """The command: a file or a directory, to stdout or to a new file."""
    try:
        if target.is_dir():
            print(migrate_directory(target, output, force=force))
        else:
            text = migrate_single(target, output, force=force)
            print(f"Written: {output}" if output else text)
    except (MigrationRefused, OSError) as exc:
        _warn(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
