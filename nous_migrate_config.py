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

import re
import sys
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


def _load_yaml(path: Path) -> dict:
    import yaml
    with open(path) as f:
        return yaml.safe_load(f) or {}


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
        if path.suffix == ".yaml" or path.suffix == ".yml":
            return _load_yaml(path)
        elif path.suffix == ".toml":
            return _load_toml(path)
    except Exception as e:
        print(f"  Warning: could not load {path.name}: {e}", file=sys.stderr)
    return None


def detect_tier(config: dict) -> str:
    model_raw = config.get("model", config.get("llm", ""))
    model = _extract_model_string(model_raw).lower()
    provider_raw = config.get("provider", "")
    if isinstance(provider_raw, dict):
        provider_raw = provider_raw.get("name", provider_raw.get("provider", ""))
    provider = str(provider_raw).lower()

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


def _extract_model_string(val: Any) -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, dict):
        for key in ("model", "primary", "name", "id"):
            if key in val and isinstance(val[key], str):
                return val[key]
        for key in ("model", "primary", "name", "id"):
            if key in val:
                return _extract_model_string(val[key])
        return "unknown"
    return str(val)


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
    model_raw = config.get("model", config.get("llm", "unknown"))
    model_str = _extract_model_string(model_raw)
    model = _sanitize_model_name(model_str)
    if _MODEL.fullmatch(model) is None:
        _warn("model %r is not a NOUS model name; wrote unknown" % (model_str,))
        return "unknown"
    return model


def extract_tools(config: dict) -> list[str]:
    tools = config.get("tools", [])
    if isinstance(tools, list):
        result = []
        for t in tools:
            if isinstance(t, str):
                result.append(t)
            elif isinstance(t, dict):
                result.append(t.get("name", t.get("id", str(t))))
        return result
    return []


def config_to_soul(config: dict, agent_id: str, *, used: set[str] | None = None) -> str:
    name = _to_pascal(str(agent_id))
    if not _is_name(name):
        raise ValueError("agent_id %r is not a NOUS name" % (agent_id,))
    if used is not None:
        base = name
        index = 1
        while name.casefold() in used:
            index += 1
            name = f"{base}_{index}"
        if index > 1:
            _warn(f"duplicate soul {base} from {agent_id!r} renamed to {name}")
        used.add(name.casefold())
    model = detect_model_name(config)
    tier = detect_tier(config)
    tools = []
    for t in extract_tools(config):
        if _is_name(t):
            tools.append(t)
        else:
            _warn("dropped tool %r: not a NOUS name" % (t,))
    temperature = config.get("temperature", config.get("temperature_default", 0.1))
    if not isinstance(temperature, (int, float)):
        temperature = 0.1
    max_tokens = config.get("max_tokens", 1500)
    if not isinstance(max_tokens, (int, float)):
        max_tokens = 1500
    omitted = [key for key in ("max_cost", "max_steps") if key in config]
    genesis = config.get("_genesis")
    if isinstance(genesis, dict) and "genome_version" in genesis:
        omitted.append("_genesis.genome_version")
    if omitted:
        _warn(f"{name}: not migrated: {', '.join(omitted)}")

    lines = []
    lines.append(f"soul {name} {{")
    lines.append(f"    mind: {model} @ {tier}")

    if tools:
        tool_str = ", ".join(tools[:10])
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
    lines.append(f"        temperature: {temperature} ~ [0.0, 1.0]")
    lines.append(f"        max_tokens: {max_tokens} ~ [500, 8000]")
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
        return config_to_soul(config, agent_id, used=used)
    except ValueError as e:
        _warn("skipped %s: %s" % (path.name, e))
        return None


def migrate_directory(agents_dir: Path, output_path: Optional[Path] = None) -> str:
    configs = list(agents_dir.glob("*.yaml")) + list(agents_dir.glob("*.yml")) + list(agents_dir.glob("*.toml"))
    configs.sort(key=lambda p: (p.stem, p.name))

    if not configs:
        return f"No agent configs found in {agents_dir}"

    souls: list[str] = []
    skipped: list[str] = []

    used: set[str] = set()
    for cfg_path in configs:
        soul = migrate_file(cfg_path, used=used)
        if soul:
            souls.append(soul)
        else:
            skipped.append(cfg_path.name)

    world_name = agents_dir.parent.name.replace("-", "_").replace(" ", "_")
    world_name = _to_pascal(world_name)
    if not _is_name(world_name):
        _warn("world name %r is not a NOUS name; wrote Migrated" % (world_name,))
        world_name = "Migrated"
    source = str(agents_dir).replace("\r", " ").replace("\n", " ")

    lines = [
        f"# {world_name}.nous — Auto-migrated from {len(souls)} YAML/TOML configs",
        "# Generated by NOUS Migration Tool",
        f"# Source: {source}",
        "",
        f"world {world_name} {{",
        "    law CostCeiling = $0.50 per cycle",
        "    law MaxLatency = 90s",
        "    heartbeat = 5m",
        "}",
        "",
    ]

    for soul in souls:
        lines.append(soul)
        lines.append("")

    result = "\n".join(lines)

    if output_path:
        output_path.write_text(result, encoding="utf-8")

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
        print("Usage: python3 migrate.py <path-to-agents-dir-or-file> [-o output.nous]")
        return 1

    target = Path(sys.argv[1])
    output = None
    if "-o" in sys.argv:
        idx = sys.argv.index("-o")
        if idx + 1 < len(sys.argv):
            output = Path(sys.argv[idx + 1])

    if target.is_dir():
        result = migrate_directory(target, output)
        print(result)
    elif target.is_file():
        soul = migrate_file(target)
        if soul:
            if output:
                output.write_text(soul, encoding="utf-8")
                print(f"Written: {output}")
            else:
                print(soul)
        else:
            print(f"Could not migrate: {target}")
            return 1
    else:
        print(f"Not found: {target}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
