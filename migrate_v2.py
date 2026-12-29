"""
NOUS Migration v2 — Μετανάστευση Πηγαίου Κώδικα (Source Migration)
====================================================================
Converts Python agent source code to .nous definitions.
Pattern detection: asyncio loops → souls, API calls → senses,
state dicts → memory, LLM clients → mind, queues → routes.
"""
from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from nous_migrate_config import (
    _CREDENTIAL, _SENSITIVE_WORD, MigrationRefused, _is_name, _plain,
    _safe_model, _sanitize_model_name, _writable_model, check_program, detect_tier,
    write_program,
)


# __s524_migrate_python_v1__ The model is the source's own string, never a
# likeness of it: from a name that says model, else a string that is a
# model's name with a number in it.
MODEL_NAMES = {"model", "model_name", "model_id", "llm", "llm_model", "deployment"}
MODEL_SHAPE = re.compile(
    r"(?:[A-Za-z0-9_.-]+/)*(?:claude|gpt|chatgpt|gemini|gemma|deepseek|llama|mistral|"
    r"mixtral|qwen|o[1-9])[A-Za-z0-9_.:-]*", re.ASCII | re.IGNORECASE)
PROVIDERS = {"anthropic", "openai", "ollama", "openrouter"}

SENSE_PATTERNS: dict[str, str] = {
    "httpx.AsyncClient": "http_request",
    "httpx.get": "http_get",
    "httpx.post": "http_post",
    "aiohttp.ClientSession": "http_request",
    "requests.get": "http_get",
    "requests.post": "http_post",
    "subprocess.run": "shell_exec",
    "os.popen": "shell_exec",
    "smtplib": "send_email",
    "telegram": "send_telegram",
    "slack_sdk": "send_slack",
    "redis": "redis_query",
    "psycopg": "db_query",
    "psycopg2": "db_query",
    "sqlite3": "db_query",
    "sqlalchemy": "db_query",
    "boto3": "aws_call",
    "google.cloud": "gcp_call",
    "websocket": "ws_connect",
    "websockets": "ws_connect",
    "bs4": "scrape_html",
    "selenium": "browser_action",
    "pandas": "data_process",
    "json.loads": "parse_json",
    "json.dumps": "serialize_json",
}


@dataclass
class DetectedSoul:
    name: str
    source_type: str
    model: str = ""
    tier: str = "Tier1"
    senses: list[str] = field(default_factory=list)
    memory_fields: list[tuple[str, str, str]] = field(default_factory=list)
    lost_fields: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    has_loop: bool = False
    has_queue_get: bool = False
    has_queue_put: bool = False
    queue_targets: list[str] = field(default_factory=list)
    queue_sources: list[str] = field(default_factory=list)
    heal_patterns: list[str] = field(default_factory=list)
    raw_statements: int = 0
    confidence: float = 0.0


@dataclass
class DetectedRoute:
    source: str
    target: str
    via: str = "queue"


@dataclass
class MigrationResult:
    source_file: Path
    souls: list[DetectedSoul] = field(default_factory=list)
    routes: list[DetectedRoute] = field(default_factory=list)
    world_name: str = ""
    imports_found: list[str] = field(default_factory=list)
    env_vars: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    nous_source: str = ""

    @property
    def ok(self) -> bool:
        return len(self.souls) > 0


class PythonAnalyzer(ast.NodeVisitor):

    def __init__(self, source_path: Path) -> None:
        self.source_path = source_path
        self.souls: list[DetectedSoul] = []
        self.routes: list[DetectedRoute] = []
        self.env_vars: list[str] = []
        self.imports: list[str] = []
        self._current_soul: Optional[DetectedSoul] = None
        self._class_map: dict[str, DetectedSoul] = {}
        self._inside_class: bool = False
        self._queue_wiring: list[tuple[str, str, str]] = []
        self._aliases: dict[str, str] = {}
        self._constants: dict[str, str] = {}

    def analyze(self, tree: ast.AST) -> None:
        self._scan_imports(tree)
        self._scan_env_vars(tree)
        self.visit(tree)
        self._scan_main_wiring(tree)
        self._infer_routes()
        self._calculate_confidence()

    def _scan_imports(self, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.imports.append(alias.name)
                    root = alias.name.split(".")[0]
                    self._aliases[alias.asname or root] = alias.name if alias.asname else root
            elif isinstance(node, ast.ImportFrom):
                if node.module and not node.level:
                    self.imports.append(node.module)
                    for alias in node.names:
                        self._aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        for node in getattr(tree, "body", []):
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self._constants[target.id] = node.value.value

    def _scan_env_vars(self, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                src = ast.dump(node)
                if "os.environ" in src or "os.getenv" in src or "getenv" in src:
                    for arg in node.args:
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            self.env_vars.append(arg.value)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        soul = DetectedSoul(
            name=node.name,
            source_type="class",
        )
        self._current_soul = soul
        self._class_map[node.name] = soul
        self._inside_class = True

        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                self._detect_memory_from_init(item, soul)

            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for sub in ast.walk(item):
                    self._detect_senses_node(sub, soul)
                    self._detect_loops(sub, soul)
                    self._detect_queues(sub, soul)
                    self._detect_heal(sub, soul)

        self._detect_model(node, soul)
        soul.raw_statements = len(list(ast.walk(node)))
        self.souls.append(soul)
        self._current_soul = None
        self._inside_class = False

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        if self._inside_class:
            return
        if node.name.startswith("_"):
            return
        if node.name == "main":
            return

        soul = DetectedSoul(
            name=node.name,
            source_type="async_func",
        )
        self._current_soul = soul

        for item in ast.walk(node):
            self._detect_senses_node(item, soul)
            self._detect_loops(item, soul)
            self._detect_queues(item, soul)
            self._detect_heal(item, soul)

        self._detect_model(node, soul)
        soul.raw_statements = len(list(ast.walk(node)))

        if soul.has_loop or soul.senses or soul.model:
            self.souls.append(soul)

        self._current_soul = None

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if self._inside_class:
            return
        if node.name.startswith("_"):
            return
        if node.name == "main":
            return

        soul = DetectedSoul(
            name=node.name,
            source_type="func",
        )
        self._current_soul = soul

        for item in ast.walk(node):
            self._detect_senses_node(item, soul)
            self._detect_loops(item, soul)
            self._detect_queues(item, soul)
            self._detect_heal(item, soul)

        self._detect_model(node, soul)
        soul.raw_statements = len(list(ast.walk(node)))

        if soul.model or (soul.senses and soul.has_loop):
            self.souls.append(soul)

        self._current_soul = None

    def _text(self, node: Any) -> Optional[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return self._constants.get(node.id)
        return None

    def _detect_model(self, root: ast.AST, soul: DetectedSoul) -> None:
        named: list[tuple[int, int, str]] = []
        shaped: list[tuple[int, int, str]] = []

        def add(name: Any, value: Any) -> None:
            text = self._text(value)
            if isinstance(name, str) and name.lower() in MODEL_NAMES and text:
                named.append((value.lineno, value.col_offset, text))

        for node in ast.walk(root):
            if isinstance(node, ast.keyword):
                add(node.arg, node.value)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    add(getattr(target, "attr", getattr(target, "id", None)), node.value)
            elif isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    add(getattr(key, "value", None), value)
            elif isinstance(node, ast.arguments):
                positional = node.posonlyargs + node.args
                for arg, value in zip(positional[len(positional) - len(node.defaults):], node.defaults):
                    add(arg.arg, value)
                for arg, value in zip(node.kwonlyargs, node.kw_defaults):
                    add(arg.arg, value)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if MODEL_SHAPE.fullmatch(node.value) and re.search("[0-9]", node.value):
                    shaped.append((node.lineno, node.col_offset, node.value))
        found = list(dict.fromkeys(text for _, _, text in sorted(named or shaped)))
        soul.models = found
        if not found:
            return
        raw = found[0].strip()
        model = _sanitize_model_name(raw) if _safe_model(raw) else "unknown"
        if not _writable_model(model):
            model = "unknown"
        soul.model = model
        providers = {self._root(name) for name in self.imports} & PROVIDERS
        soul.tier = detect_tier({"model": raw if model != "unknown" else "",
                                 "provider": providers.pop() if len(providers) == 1 else ""})

    @staticmethod
    def _root(name: str) -> str:
        return name.split(".")[0].lower()

    def _detect_senses_node(self, node: ast.AST, soul: DetectedSoul) -> None:
        if not isinstance(node, ast.Call):
            return
        chain = self._extract_call_chain(node)
        if not chain or chain[0] not in self._aliases:
            return
        called = ".".join([self._aliases[chain[0]], *chain[1:]]).lower() + "."
        for pattern, sense_name in SENSE_PATTERNS.items():
            if called.startswith(pattern.lower() + ".") and sense_name not in soul.senses:
                soul.senses.append(sense_name)

    def _extract_call_chain(self, node: ast.Call) -> list[str]:
        parts: list[str] = []
        current = node.func
        while True:
            if isinstance(current, ast.Attribute):
                parts.append(current.attr)
                current = current.value
            elif isinstance(current, ast.Name):
                parts.append(current.id)
                break
            elif isinstance(current, ast.Call):
                sub = self._extract_call_chain(current)
                parts.extend(sub)
                break
            else:
                break
        parts.reverse()
        return parts

    def _detect_memory_from_init(self, node: ast.FunctionDef, soul: DetectedSoul) -> None:
        for stmt in ast.walk(node):
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                        if target.value.id == "self":
                            fname = target.attr
                            if fname.startswith("_"):
                                continue
                            if any(skip in fname.lower() for skip in ("queue", "client", "session", "anthropic", "lock", "semaphore", "event")):
                                continue
                            soul.memory_fields = [f for f in soul.memory_fields if f[0] != fname]
                            soul.lost_fields = [f for f in soul.lost_fields if f != fname]
                            if not _is_name(fname):
                                soul.lost_fields.append("a field whose name is not a NOUS name")
                                continue
                            if not _free_field(fname):
                                soul.lost_fields.append(f"{fname} (a word of NOUS, not written)")
                                continue
                            ftype, fdefault, kept = _field(fname, stmt.value)
                            soul.memory_fields.append((fname, ftype, fdefault))
                            if not kept:
                                soul.lost_fields.append(fname)

    def _detect_loops(self, node: ast.AST, soul: DetectedSoul) -> None:
        if isinstance(node, ast.While):
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                soul.has_loop = True
        elif isinstance(node, (ast.AsyncFor,)):
            soul.has_loop = True

    def _detect_queues(self, node: ast.AST, soul: DetectedSoul) -> None:
        if not isinstance(node, ast.Call):
            return
        chain = self._extract_call_chain(node)
        chain_str = ".".join(chain).lower()
        if "put" in chain or "put_nowait" in chain:
            soul.has_queue_put = True
            for part in chain:
                if "queue" in part.lower() or "output" in part.lower():
                    soul.queue_targets.append(part)
        if "get" in chain and ("queue" in chain_str or "input" in chain_str or "channel" in chain_str):
            soul.has_queue_get = True
            for part in chain:
                if "queue" in part.lower() or "input" in part.lower():
                    soul.queue_sources.append(part)

    def _detect_heal(self, node: ast.AST, soul: DetectedSoul) -> None:
        if isinstance(node, ast.ExceptHandler):
            if node.type:
                caught = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
                for exc in caught:
                    exc_name = getattr(exc, "attr", getattr(exc, "id", ""))
                    if exc_name:
                        soul.heal_patterns.append(exc_name.lower())

    def _scan_main_wiring(self, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name == "main":
                    self._parse_main_body(node)

    def _parse_main_body(self, node: ast.AST) -> None:
        var_to_class: dict[str, str] = {}
        queue_vars: set[str] = set()

        for stmt in ast.walk(node):
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    tname = ""
                    if isinstance(target, ast.Name):
                        tname = target.id
                    if not tname:
                        continue
                    if isinstance(stmt.value, ast.Call):
                        if isinstance(stmt.value.func, ast.Name):
                            cname = stmt.value.func.id
                            if cname in self._class_map:
                                var_to_class[tname] = cname
                            elif "queue" in cname.lower() or cname == "Queue":
                                queue_vars.add(tname)
                        elif isinstance(stmt.value.func, ast.Attribute):
                            attr_chain = []
                            cur = stmt.value.func
                            while isinstance(cur, ast.Attribute):
                                attr_chain.append(cur.attr)
                                cur = cur.value
                            if isinstance(cur, ast.Name):
                                attr_chain.append(cur.id)
                            attr_chain.reverse()
                            full = ".".join(attr_chain)
                            if "queue" in full.lower():
                                queue_vars.add(tname)

            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                        var = target.value.id
                        attr = target.attr
                        if isinstance(stmt.value, ast.Name) and stmt.value.id in queue_vars:
                            queue_name = stmt.value.id
                            class_name = var_to_class.get(var, var)
                            if "output" in attr.lower():
                                self._queue_wiring.append((class_name, queue_name, "output"))
                            elif "input" in attr.lower():
                                self._queue_wiring.append((class_name, queue_name, "input"))

    def _infer_routes(self) -> None:
        outputs: dict[str, str] = {}
        inputs: dict[str, str] = {}

        for class_name, queue_name, direction in self._queue_wiring:
            if direction == "output":
                outputs[queue_name] = class_name
            elif direction == "input":
                inputs[queue_name] = class_name

        for queue_name in outputs:
            if queue_name in inputs:
                src = outputs[queue_name]
                tgt = inputs[queue_name]
                self.routes.append(DetectedRoute(src, tgt, via=queue_name))

        if not self.routes:
            producers = [s for s in self.souls if s.has_queue_put]
            consumers = [s for s in self.souls if s.has_queue_get]
            if len(producers) == 1 and len(consumers) == 1 and producers[0].name != consumers[0].name:
                self.routes.append(DetectedRoute(producers[0].name, consumers[0].name))

    def _calculate_confidence(self) -> None:
        for soul in self.souls:
            score = 0.0
            if soul.model:
                score += 0.3
            if soul.senses:
                score += 0.2
            if soul.has_loop:
                score += 0.15
            if soul.memory_fields:
                score += 0.15
            if soul.heal_patterns:
                score += 0.1
            if soul.has_queue_put or soul.has_queue_get:
                score += 0.1
            soul.confidence = min(score, 1.0)


# A name that is free as the first field can be a word of NOUS after a
# default, so it is tried after each kind of default.
_AROUND = ('memory { @: string = ""\n @: int = 0\n @: bool = true\n @: float = 0.0\n'
           ' @: map = %{}\n @: [string] = []\n @: int = -1\n a: int = 0 }')


@lru_cache(maxsize=4096)
def _free_field(name: str) -> bool:
    from parser import parse_nous
    try:
        parse_nous(f"soul A {{ {_AROUND.replace('@', name)} }}")
    except Exception:
        return False
    return True


_SECRET_NAME = re.compile(r"(?:^|_)(?:token|passwd|passphrase|credentials?|private_key)(?:$|_)",
                          re.ASCII | re.IGNORECASE)
_URL_LOGIN = re.compile(r"://[^/\s]*:[^/\s]*@")


def _secret(name: str, text: str) -> bool:
    return bool(_SENSITIVE_WORD.search(name) or _SECRET_NAME.search(name)
                or _URL_LOGIN.search(text)
                or any(_CREDENTIAL.search(part) for part in re.split(r"[^\w./:+-]+", text)))


def _field(name: str, node: ast.AST) -> tuple[str, str, bool]:
    """Type and default of a memory field, and whether the default is the
    source's value. NOUS strings have no escapes, so a text that would
    need one is not written."""
    try:
        value = ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("dict", "list", "set")):
            kind = ("map", "%{}") if node.func.id == "dict" else ("[string]", "[]")
            return (*kind, not node.args and not node.keywords)
        return "string", '""', False
    if isinstance(value, bool):
        return "bool", str(value).lower(), True
    if isinstance(value, int):
        return "int", str(value), True
    if isinstance(value, float):
        if not math.isfinite(value):
            return "float", "0.0", False
        return "float", _plain(value), True
    if isinstance(value, str):
        plain = value.isprintable() and '"' not in value and "\\" not in value
        kept = plain and not _secret(name, value)
        return "string", f'"{value}"' if kept else '""', kept
    if isinstance(value, dict):
        return "map", "%{}", not value
    if isinstance(value, (list, set)):
        return "[string]", "[]", not value
    return "string", '""', False


def _to_pascal(name: str) -> str:
    parts = name.replace("-", "_").split("_")
    return "".join(p[0].upper() + p[1:] for p in parts if p)


def _name_souls(result: MigrationResult) -> None:
    """Give each soul a NOUS name of its own; the routes follow."""
    used: set[str] = set()
    names: dict[str, str] = {}
    kept = []
    for soul in result.souls:
        base = name = _to_pascal(soul.name)
        if not _is_name(base):
            result.warnings.append("skipped a class or function whose name is not a NOUS name")
            continue
        index = 1
        while name.casefold() in used:
            index += 1
            name = f"{base}_{index}"
        if index > 1:
            result.warnings.append(f"{soul.name} meets another soul's name, renamed to {name}")
        used.add(name.casefold())
        names.setdefault(soul.name, name)
        soul.name = name
        kept.append(soul)
    result.souls = kept
    result.routes = [DetectedRoute(names[r.source], names[r.target], r.via) for r in result.routes
                     if r.source in names and r.target in names]


def generate_nous(result: MigrationResult) -> str:
    lines: list[str] = []
    world_name = result.world_name or _to_pascal(result.source_file.stem.replace(" ", "_"))
    if not _is_name(world_name):
        world_name = "Migrated"
    file_name = "".join(c if c.isprintable() else " " for c in result.source_file.name)

    lines.append(f"# {world_name}.nous — Auto-migrated from {file_name}")
    lines.append(f"# Detected: {len(result.souls)} souls, {len(result.routes)} routes")
    lines.append("# Review all generated code before use")
    lines.append("")

    lines.append(f"world {world_name} {{")
    lines.append("    law CostCeiling = $0.50 per cycle")
    lines.append("    law MaxLatency = 60s")
    lines.append("    heartbeat = 5m")
    lines.append("}")
    lines.append("")

    msg_pairs: list[tuple[str, str]] = []
    for route in result.routes:
        msg_name = f"{route.source}Signal"
        lines.append(f"message {msg_name} {{")
        lines.append("    data: string")
        lines.append("    timestamp: float")
        lines.append("}")
        lines.append("")
        msg_pairs.append((route.source, msg_name))

    for soul in result.souls:
        soul_name = soul.name
        lines.append(f"soul {soul_name} {{")

        lines.append(f"    mind: {soul.model or 'unknown'} @ {soul.tier}")

        if soul.senses:
            senses_str = ", ".join(soul.senses)
            lines.append(f"    senses: [{senses_str}]")

        if soul.memory_fields:
            lines.append("")
            lines.append("    memory {")
            for fname, ftype, fdefault in soul.memory_fields:
                lines.append(f"        {fname}: {ftype} = {fdefault}")
            lines.append("    }")

        lines.append("")
        lines.append("    instinct {")

        is_listener = any(r.target == soul.name or r.target == soul_name for r in result.routes)
        is_speaker = any(r.source == soul.name or r.source == soul_name for r in result.routes)

        if is_listener:
            for route in result.routes:
                if route.target == soul.name or route.target == soul_name:
                    src_pascal = route.source
                    msg_name = f"{route.source}Signal"
                    lines.append(f"        let signal = listen {src_pascal}::{msg_name}")
            lines.append("        # TODO: implement processing logic")
        else:
            for sense in soul.senses[:3]:
                lines.append(f"        let result = sense {sense}()")
            if not soul.senses:
                lines.append("        # TODO: implement instinct logic")

        if is_speaker:
            for route in result.routes:
                if route.source == soul.name or route.source == soul_name:
                    msg_name = f"{route.source}Signal"
                    lines.append(f'        speak {msg_name}(data: "result", timestamp: 0)')

        lines.append("    }")

        lines.append("")
        lines.append("    dna {")
        lines.append("        temperature: 0.3 ~ [0.1, 0.9]")
        lines.append("    }")

        lines.append("")
        lines.append("    heal {")
        heal_set = set(soul.heal_patterns)
        if not heal_set:
            lines.append("        # the source has no error handling; NOUS requires a heal block")
        if "timeout" in heal_set or "timeouterror" in heal_set:
            lines.append("        on timeout => retry(3, exponential)")
        if "connectionerror" in heal_set or "httperror" in heal_set:
            lines.append("        on api_error => retry(2, exponential)")
        if not heal_set & {"timeout", "timeouterror", "connectionerror", "httperror"}:
            lines.append("        on timeout => retry(2, exponential)")
        lines.append("    }")

        lines.append("}")
        lines.append("")

    if result.routes:
        lines.append("nervous_system {")
        for route in result.routes:
            lines.append(f"    {route.source} -> {route.target}")
        lines.append("}")
        lines.append("")

    return "\n".join(lines)


def migrate_python(source: Path, output: Optional[Path] = None, *,
                   force: bool = False) -> MigrationResult:
    """Read a Python file, never run it. The program is checked before it
    is written; with no soul found nothing is written."""
    try:
        tree = ast.parse(source.read_bytes(), filename=source.name)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise MigrationRefused(f"{source.name} is not readable Python "
                               f"({type(exc).__name__}); nothing written") from None

    analyzer = PythonAnalyzer(source)
    analyzer.analyze(tree)

    result = MigrationResult(
        source_file=source,
        souls=analyzer.souls,
        routes=analyzer.routes,
        world_name=_to_pascal(source.stem.replace(" ", "_")),
        imports_found=analyzer.imports,
        env_vars=analyzer.env_vars,
    )
    _name_souls(result)

    if not result.souls:
        result.warnings.append("No soul candidates detected in source; nothing written")
        return result

    for s in result.souls:
        if s.confidence < 0.3:
            result.warnings.append(f"Low confidence ({s.confidence:.0%}) for soul '{s.name}' — review carefully")
        if s.model in ("", "unknown"):
            why = "no model found" if not s.models else "no model written, its name is not a NOUS name"
            result.warnings.append(f"{s.name}: {why}, wrote unknown")
        elif len(s.models) > 1:
            result.warnings.append(f"{s.name}: {len(s.models)} models in the source, wrote the first, {s.model}")
        if s.lost_fields:
            result.warnings.append(f"{s.name}: memory without its value: {', '.join(s.lost_fields)}")

    result.nous_source = generate_nous(result)
    check_program(result.nous_source, [s.name for s in result.souls])
    if output:
        write_program(output, result.nous_source, force=force, source=source)

    return result


def print_migration_report(result: MigrationResult) -> None:
    print(f"\n{'='*50}")
    print(f"NOUS Migration v2 — {result.source_file.name}")
    print(f"{'='*50}")
    print(f"Source:     {result.source_file}")
    print(f"Souls:      {len(result.souls)}")
    print(f"Routes:     {len(result.routes)}")
    print(f"Imports:    {len(result.imports_found)}")
    print(f"Env vars:   {len(result.env_vars)}")

    if result.souls:
        print("\nDetected Souls:")
        for s in result.souls:
            wake = "LISTENER" if s.has_queue_get else "HEARTBEAT"
            model_info = f"{s.model} @ {s.tier}" if s.model else "undetected"
            print(f"  {s.name:20s} | {s.source_type:10s} | {model_info:25s} | {wake:10s} | confidence: {s.confidence:.0%}")
            if s.senses:
                print(f"    senses: {', '.join(s.senses)}")
            if s.memory_fields:
                print(f"    memory: {len(s.memory_fields)} fields")

    if result.routes:
        print("\nDetected Routes:")
        for r in result.routes:
            print(f"  {r.source} -> {r.target}")

    if result.warnings:
        print("\nWarnings:")
        for w in result.warnings:
            print(f"  ⚠ {w}")

    if result.ok:
        print(f"\nGenerated: {len(result.nous_source.splitlines())} lines of .nous")
