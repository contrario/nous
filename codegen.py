"""
NOUS CodeGen v2 — Γέννηση (Genesis)
=====================================
Transforms the Living AST into production-grade Python 3.11+ asyncio code.
Event-driven architecture: entrypoint souls wake on heartbeat,
listener souls wake on message. Circuit breaker enforces cost ceiling.
Sense cache deduplicates API calls.
"""
from __future__ import annotations

import math
from typing import Any

from ast_nodes import (
    duration_seconds,
    NousProgram, SoulNode, HealActionNode, HealStrategy, iter_route_edges,
    LetNode, RememberNode, SpeakNode, GuardNode, SenseCallNode, SleepNode,
    IfNode, ForNode, LawCost, LawDuration, LawBool, LawInt, LawConstitutional,
)


class NousCodeGen:
    """Generates Python 3.11+ asyncio code with event-driven runtime."""

    _policies_on: bool = False

    def __init__(self, program: NousProgram) -> None:
        self.program = program
        self.indent_level = 0
        self.lines: list[str] = []
        self._uses_clock = False
        self._typing_names: set[str] = set()
        self._current_memory_fields: set[str] = set()
        self._metric_names: set[str] = set()
        self._current_locals: set[str] = set()
        self._sender_attr = "name"
        self._needs_sender_ref = False
        self._message_fields = {
            message.name: {field.name: field.type_expr for field in message.fields}
            for message in program.messages
        }
        self._routes: list[tuple[str, str]] = []
        self._incoming: dict[str, list[str]] = {}
        self._outgoing: dict[str, list[str]] = {}
        self._entrypoints: set[str] = set()
        self._listeners: set[str] = set()
        self._cost_ceiling: float = 0.10
        self._heartbeat_seconds: int | float = 300
        self._cross_inputs: dict[str, str] = {}
        self._cross_outputs: set[tuple[str, str, str]] = set()
        self._analyze_topology()



    def _emit_mood_engine_import(self) -> None:
        has_emotions = any(s.emotions and s.emotions.enabled for s in self.program.souls)
        if not has_emotions:
            return
        self._emit("from mood_engine import MoodEngine, MoodConfig")

    def _emit_mood_engine_init(self, emotions_node) -> None:
        if emotions_node is None:
            self._emit("self._mood = None")
            return
        if not getattr(emotions_node, "enabled", True):
            self._emit("self._mood = None")
            return
        e = emotions_node
        parts = [
            "enabled=True",
            f"valence={e.valence}",
            f"arousal={e.arousal}",
            f"confidence={e.confidence}",
            f"fatigue={e.fatigue}",
            f"decay_rate={e.decay_rate}",
            f"fatigue_per_cycle={e.fatigue_per_cycle}",
        ]
        self._emit(f"self._mood = MoodEngine(MoodConfig({', '.join(parts)}))")

    def _emit_custom_sense_registration(self) -> None:
        senses = getattr(self.program, "custom_senses", None) or []
        if not senses:
            return
        self._emit_blank()
        self._emit("# ═══ Custom Senses v2 — register registry-backed tools ═══")
        self._emit("from sense_registry import SenseDef, SenseRegistry")
        self._emit("_custom_sense_registry = SenseRegistry()")
        self._emit("try:")
        self._indent()
        self._emit("if _telemetry is not None:")
        self._indent()
        self._emit("_custom_sense_registry.set_telemetry(_telemetry, \"runtime\")")
        self._dedent()
        self._dedent()
        self._emit("except NameError:")
        self._indent()
        self._emit("pass")
        self._dedent()
        for s in senses:
            parts: list[str] = [f"name={s.name!r}"]
            if s.description is not None:
                parts.append(f"description={s.description!r}")
            if s.http_get is not None:
                parts.append(f"http_get={s.http_get!r}")
            if s.http_post is not None:
                parts.append(f"http_post={s.http_post!r}")
            if s.shell is not None:
                parts.append(f"shell={s.shell!r}")
            if s.method is not None:
                parts.append(f"method={s.method!r}")
            parts.append(f"timeout={s.timeout}")
            if s.headers:
                parts.append(f"headers={dict(s.headers)!r}")
            if s.body_template is not None:
                parts.append(f"body_template={s.body_template!r}")
            parts.append(f"returns={s.returns!r}")
            parts.append(f"cache_ttl={s.cache_ttl}")
            self._emit(f"_custom_sense_registry.register(SenseDef({', '.join(parts)}))")
        self._emit("def _make_custom_sense_tool(_reg, _name):")
        self._indent()
        self._emit("async def _fn(**kwargs):")
        self._indent()
        self._emit("return await _reg.invoke(_name, kwargs)")
        self._dedent()
        self._emit("return _fn")
        self._dedent()
        self._emit("for _sn in _custom_sense_registry.names():")
        self._indent()
        self._emit("rt.sense_executor.register_tool(_sn, _make_custom_sense_tool(_custom_sense_registry, _sn))")
        self._dedent()
        self._emit_blank()

    def _analyze_topology(self) -> None:
        # __session69_codegen_topology_stage2_v1__
        for src, tgt, _kind in iter_route_edges(self.program.nervous_system):
            self._routes.append((src, tgt))

        for src, tgt in self._routes:
            self._outgoing.setdefault(src, []).append(tgt)
            self._incoming.setdefault(tgt, []).append(src)

        soul_names = {s.name for s in self.program.souls}
        self._listeners = soul_names & set(self._incoming.keys())
        for soul in self.program.souls:
            if not soul.instinct or not soul.instinct.statements:
                continue
            first = soul.instinct.statements[0]
            if isinstance(first, LetNode) and isinstance(first.value, dict):
                expr = first.value
                if expr.get("kind") == "listen" and expr.get("world"):
                    if soul.name in self._listeners:
                        raise ValueError(f"Ambiguous local and cross-world wake route for {soul.name}")
                    self._cross_inputs[soul.name] = self._cross_channel(expr)
                    self._listeners.add(soul.name)
        self._entrypoints = soul_names - self._listeners

        if self.program.world:
            hb = self.program.world.heartbeat
            if hb:
                self._heartbeat_seconds = duration_seconds(hb, heartbeat=True)
            for law in self.program.world.laws:
                if isinstance(law.expr, LawCost) and law.expr.per == "cycle":
                    self._cost_ceiling = law.expr.amount

    def generate(self, node_filter: str | None = None) -> str:
        # __codegen_replay_config_v1__
        # A world with policies asks them whether or not it records.
        # __s525_ask_apart_from_record_v1__
        self._policies_on = bool(
            self.program.world is not None
            and getattr(self.program.world, "policies", None)
        )
        self._replay_on = bool(
            self.program.world
            and getattr(self.program.world, "replay", None)
            and getattr(self.program.world.replay, "enabled", False)
            and getattr(self.program.world.replay, "mode", "off") != "off"
        )
        self._node_filter = node_filter
        self.lines.clear()
        self._uses_clock = False
        self._typing_names.clear()
        self._emit_law_constants()
        self._emit_blank()
        self._emit_policy_constants()
        self._emit_message_classes()
        self._emit_blank()
        if hasattr(self.program, 'noesis') and self.program.noesis:
            self._emit_noesis_init()
        self._emit_soul_classes()
        if self.program.topology and self.program.topology.servers:
            self._emit_build_distributed_runtime()
        else:
            self._emit_build_runtime()
        if self._needs_sender_ref:
            self._emit_blank()
            self._emit("def _nous_sender_ref(value, sender, name, depth):")
            self._indent()
            self._emit("if depth and isinstance(value, (list, tuple)):")
            self._indent()
            self._emit("return [_nous_sender_ref(item, sender, name, depth - 1) for item in value]")
            self._dedent()
            self._emit("return name if depth == 0 and value is sender else value")
            self._dedent()
        self._emit_main()
        body, self.lines = self.lines, []
        self._emit_header()
        self._emit_imports()
        self._emit_blank()
        self.lines.extend(body)
        return "\n".join(self.lines)

    def _emit(self, text: str = "") -> None:
        if not text:
            self.lines.append("")
        else:
            self.lines.append("    " * self.indent_level + text)

    def _emit_blank(self) -> None:
        self.lines.append("")

    def _indent(self) -> None:
        self.indent_level += 1

    def _dedent(self) -> None:
        self.indent_level = max(0, self.indent_level - 1)

    def _emit_header(self) -> None:
        world_name = self.program.world.name if self.program.world else "Unknown"
        self._emit('"""')
        self._emit(f"NOUS Generated Code — {world_name}")
        self._emit("Auto-generated from .nous source. Do not edit manually.")
        self._emit("Runtime: Python 3.11+ asyncio | Event-Driven Architecture")
        self._emit('"""')

    def _emit_imports(self) -> None:
        self._emit("from __future__ import annotations")
        self._emit_blank()
        self._emit("import asyncio")
        self._emit("import logging")
        if self._uses_clock:
            self._emit("import time")
        if self.program.souls:
            self._typing_names.add("Any")
        if self._typing_names:
            self._emit("from typing import " + ", ".join(sorted(self._typing_names)))
        self._emit_blank()
        self._emit("try:")
        self._indent()
        self._emit("from pydantic import BaseModel, Field")
        self._dedent()
        self._emit("except ImportError:")
        self._indent()
        self._emit("BaseModel = object")
        self._emit("def Field(**kw): return kw.get('default')")
        self._dedent()
        self._emit_blank()
        distributed = bool(self.program.topology and self.program.topology.servers)
        runtime_names = ["NousRuntime"]
        if self.program.souls:
            runtime_names.extend(["SoulRunner", "SoulWakeStrategy"])
        if distributed:
            runtime_names.append("DistributedRuntime")
        self._emit("from runtime import " + ", ".join(runtime_names))
        if not distributed and any(s.mitosis for s in self.program.souls):
            self._emit("from mitosis_engine import MitosisEngine, MitosisConfig")
        if not distributed and any(s.immune_system for s in self.program.souls):
            self._emit("from immune_engine import ImmuneEngine, ImmuneConfig")
        has_telemetry = self.program.world and self.program.world.telemetry and self.program.world.telemetry.enabled
        if has_telemetry:
            self._emit("from telemetry_engine import TelemetryEngine, TelemetryConfig")
        self._emit_mood_engine_import()
        if not distributed and any(s.dream_system for s in self.program.souls):
            self._emit("from dream_engine import DreamEngine, DreamConfig")
        if not distributed and self._replay_on:
            self._emit("from types import SimpleNamespace as _ReplaySimpleNamespace")
        self._emit_blank()
        self._emit("log = logging.getLogger('nous.runtime')")

    def _emit_noesis_init(self) -> None:
        config = self.program.noesis
        lattice = config.lattice_path or "noesis_lattice.json"
        threshold = config.oracle_threshold
        auto_learn = config.auto_learn
        self._emit("# ═══ Noesis Symbolic Intelligence ═══")
        self._emit("from noesis_engine import NoesisEngine")
        self._emit("from pathlib import Path as _NoesisPath")
        self._emit("_noesis_engine = NoesisEngine()")
        self._emit(f'_noesis_lattice_path = _NoesisPath("{lattice}")')
        self._emit("if _noesis_lattice_path.exists():")
        self._emit("    _noesis_engine.load(_noesis_lattice_path)")
        self._emit(f"_noesis_engine.oracle.confidence_threshold = {threshold}")
        self._emit(f"_noesis_auto_learn = {auto_learn}")
        self._emit_blank()

    def _emit_law_constants(self) -> None:  # __session86_b2_law_constants_v1__
        world = self.program.world
        if world is not None:
            self._emit("# ═══ World Laws ═══")
            self._emit_blank()
            self._emit(f'WORLD_NAME = "{world.name}"')
        self._emit(f"HEARTBEAT_SECONDS = {self._heartbeat_seconds}")
        self._emit(f"COST_CEILING = {self._cost_ceiling}")

        if world is None:
            return
        for law in world.laws:
            name = f"LAW_{law.name.upper()}"
            if isinstance(law.expr, LawCost):
                self._emit(f"{name} = {law.expr.amount}")
            elif isinstance(law.expr, LawDuration):
                self._emit(f"{name} = {law.expr.value}")
            elif isinstance(law.expr, LawBool):
                self._emit(f"{name} = {law.expr.value}")
            elif isinstance(law.expr, LawInt):
                self._emit(f"{name} = {law.expr.value}")
            elif isinstance(law.expr, LawConstitutional):
                self._emit(f"{name} = {law.expr.count}")

        self._emit_blank()
        ep_list = sorted(self._entrypoints)
        ls_list = sorted(self._listeners)
        self._emit(f"ENTRYPOINT_SOULS = {ep_list}")
        self._emit(f"LISTENER_SOULS = {ls_list}")

    def _emit_message_classes(self) -> None:
        if not self.program.messages:
            return
        self._emit("# ═══ Message Types ═══")
        self._emit_blank()
        for msg in self.program.messages:
            self._emit(f"class {msg.name}(BaseModel):")
            self._indent()
            if not msg.fields:
                self._emit("pass")
            else:
                for f in msg.fields:
                    py_type = self._type_to_python(f.type_expr)
                    if f.default is not None:
                        self._emit(f"{f.name}: {py_type} = {self._value_to_python(f.default)}")
                    else:
                        self._emit(f"{f.name}: {py_type}")
            self._dedent()
            self._emit_blank()

    def _emit_soul_classes(self) -> None:
        self._emit("# ═══ Soul Definitions ═══")
        for soul in self.program.souls:
            self._emit_blank()
            self._emit_soul(soul)

    @staticmethod
    def _cross_channel(expr: dict) -> str:
        return f"@{expr['world']}::{expr['soul']}::{expr['type']}"

    def _delivery_binding(self, soul: SoulNode) -> str | None:
        if self.program.topology and self.program.topology.servers:
            return None
        if self._replay_on or (soul.emotions and soul.emotions.enabled):
            return None
        if not soul.instinct or not soul.instinct.statements:
            return None
        first = soul.instinct.statements[0]
        if not isinstance(first, LetNode) or not isinstance(first.value, dict):
            return None
        expr = first.value
        if expr.get("kind") != "listen" or first.name == "self":
            return None
        if expr.get("world"):
            if soul.memory and any(f.name == "_deliver" for f in soul.memory.fields):
                return None
            return first.name
        src, kind = expr.get("soul"), expr.get("type")
        if not src or not kind or self._incoming.get(soul.name) != [src]:
            return None
        sender = self._find_soul(src)
        if not sender or self._find_speak_type(sender) != kind:
            return None
        channel = f"{src}_{kind}"
        if any(other.name != src and channel.startswith(other.name + "_")
               and any(channel == f"{other.name}_{msg.name}" for msg in self.program.messages)
               for other in self.program.souls):
            return None
        if soul.memory and any(f.name == "_deliver" for f in soul.memory.fields):
            return None
        return first.name

    def _emit_soul(self, soul: SoulNode) -> None:
        is_listener = soul.name in self._listeners
        wake = "LISTENER" if is_listener else "HEARTBEAT"

        self._current_memory_fields = set()
        if soul.memory and soul.memory.fields:
            for _f in soul.memory.fields:
                _fname = _f.name if hasattr(_f, 'name') else str(_f)
                self._current_memory_fields.add(_fname)
        self._current_locals = set()
        self._emit(f"class Soul_{soul.name}:")
        self._indent()
        self._emit(f'"""Soul: {soul.name} | Wake: {wake}"""')
        self._emit_blank()

        self._emit("def __init__(self, runtime: NousRuntime) -> None:")
        self._indent()
        self._sender_attr = "name"
        if "name" in self._current_memory_fields:
            self._sender_attr = "_nous_sender_name"
            while self._sender_attr in self._current_memory_fields:
                self._sender_attr += "_"
        self._emit(f'self.{self._sender_attr} = "{soul.name}"')
        self._emit("self._runtime = runtime")
        self._emit_mood_engine_init(soul.emotions)
        if soul.mind:
            self._emit(f'self.model = "{soul.mind.model}"')
            self._emit(f'self.tier = "{soul.mind.tier.value}"')
        else:
            self._emit('self.model = "unknown"')
            self._emit('self.tier = "Tier1"')
        self._emit(f"self.senses = {soul.senses}")
        self._emit("self.cycle_count = 0")

        if soul.memory:
            for f in soul.memory.fields:
                default = self._value_to_python(f.default)
                self._emit(f"self.{f.name} = {default}")

        if soul.dna:
            for gene in soul.dna.genes:
                self._emit(f"self.dna_{gene.name} = {self._value_to_python(gene.value)}")

        self._dedent()
        self._emit_blank()

        # __codegen_sense_wrap_v1__
        self._emit("async def _sense(self, tool_name: str, **kwargs: Any) -> Any:")
        self._indent()
        _has_mood = soul.emotions is not None and soul.emotions.enabled
        if getattr(self, "_replay_on", False) or self._policies_on:
            # Route every sense call through replay_ctx. The lambda forms the
            # real executor. Mood signals (if any) wrap the ctx call.
            self._emit(f'_soul_name = "{soul.name}"')
            self._emit("_exec = lambda: self._runtime.sense_executor.call(tool_name, kwargs)")
            if _has_mood:
                self._emit("try:")
                self._indent()
                self._emit("_result = await self._runtime.replay_ctx.record_or_replay_sense(")
                self._indent()
                self._emit("soul=_soul_name, cycle=self.cycle_count,")
                self._emit("sense_name=tool_name, args=kwargs, execute=_exec,")
                self._dedent()
                self._emit(")")
                self._emit("if self._mood: self._mood.record_event(\"sense_ok\")")
                self._emit("return _result")
                self._dedent()
                self._emit("except Exception:")
                self._indent()
                self._emit("if self._mood: self._mood.record_event(\"sense_error\")")
                self._emit("raise")
                self._dedent()
            else:
                self._emit("return await self._runtime.replay_ctx.record_or_replay_sense(")
                self._indent()
                self._emit("soul=_soul_name, cycle=self.cycle_count,")
                self._emit("sense_name=tool_name, args=kwargs, execute=_exec,")
                self._dedent()
                self._emit(")")
        elif _has_mood:
            self._emit("try:")
            self._indent()
            self._emit("_result = await self._runtime.sense_executor.call(tool_name, kwargs)")
            self._emit("if self._mood: self._mood.record_event(\"sense_ok\")")
            self._emit("return _result")
            self._dedent()
            self._emit("except Exception:")
            self._indent()
            self._emit("if self._mood: self._mood.record_event(\"sense_error\")")
            self._emit("raise")
            self._dedent()
        else:
            self._emit("return await self._runtime.sense_executor.call(tool_name, kwargs)")
        self._dedent()
        self._emit_blank()

        # __codegen_cycle_wrap_v1__
        self._emit("async def instinct(self) -> None:")
        self._indent()
        self._emit(f'"""Instinct cycle for {soul.name}"""')
        binding = self._delivery_binding(soul)
        if soul.name in self._cross_inputs and not binding:
            raise ValueError(f"Unsupported cross-world listener mode for {soul.name}")
        if binding:
            self._emit_statement(soul.instinct.statements[0], soul.name)
            self._emit(f"await self._deliver({binding})")
            self._dedent()
            self._emit_blank()
            self._emit(f"async def _deliver(self, {binding}: Any) -> None:")
            self._indent()
            self._emit('"""Continue with the parcel already removed from the wake channel."""')
        _has_mood = soul.emotions is not None and soul.emotions.enabled
        _replay_on = getattr(self, "_replay_on", False)
        if _replay_on:
            self._emit("self.cycle_count += 1")
            self._emit(f'self._runtime.replay_ctx.record_cycle_start("{soul.name}", self.cycle_count)')
            self._emit("try:")
            self._indent()
        elif self._policies_on and not (soul.memory and any(
                f.name == "cycle_count" for f in soul.memory.fields)):
            self._emit("self.cycle_count += 1")
        if _has_mood:
            self._emit("if self._mood: self._mood.on_cycle_start()")
            self._emit("try:")
            self._indent()
        if soul.instinct and soul.instinct.statements:
            for stmt in soul.instinct.statements[1 if binding else 0:]:
                self._emit_statement(stmt, soul.name)
        else:
            self._emit("pass")
        if _has_mood:
            self._emit("if self._mood: self._mood.record_event(\"cycle_ok\")")
            self._dedent()
            self._emit("except Exception:")
            self._indent()
            self._emit("if self._mood: self._mood.record_event(\"cycle_failed\")")
            self._emit("raise")
            self._dedent()
        if _replay_on:
            self._emit(f'self._runtime.replay_ctx.record_cycle_end("{soul.name}", self.cycle_count, "ok")')
            self._dedent()
            self._emit("except Exception:")
            self._indent()
            self._emit(f'self._runtime.replay_ctx.record_cycle_end("{soul.name}", self.cycle_count, "error")')
            self._emit("raise")
            self._dedent()
        self._dedent()
        self._emit_blank()

        self._emit("async def heal(self, error: Exception) -> bool | None:")
        self._indent()
        self._emit("error_type = type(error).__name__.lower()")
        if soul.heal and soul.heal.rules:
            for i, rule in enumerate(soul.heal.rules):
                keyword = "if" if i == 0 else "elif"
                timeout = "isinstance(error, TimeoutError) or " if rule.error_type == "timeout" else ""
                self._emit(f'{keyword} {timeout}error_type == "{rule.error_type}" or "{rule.error_type}" in str(error).lower():')
                self._indent()
                for action in rule.actions:
                    self._emit_heal_action(action)
                retry = any(a.strategy == HealStrategy.RETRY for a in rule.actions)
                self._emit("return _recovered" if retry else "return True")
                self._dedent()
            self._emit("log.warning(f'{self.name}: unhandled error: {error}')")
            self._emit("return False")
        else:
            self._emit("log.warning(f'{self.name}: no heal rules, error: {error}')")
            self._emit("return False")
        self._dedent()


        if soul.mitosis:
            self._emit_blank()
            self._emit_mitosis_methods(soul)

        self._dedent()

    def _emit_metric_check(self, soul: SoulNode, method: str, expression: Any) -> None:
        self._emit(f"def {method}(self, _metrics=None) -> bool:")
        self._indent()
        self._emit("metrics = {")
        self._indent()
        self._emit('"cycle_count": self.cycle_count,')
        self._emit('"queue_depth": getattr(self, "_queue_depth", 0),')
        self._emit('"latency": getattr(self, "_last_latency", 0.0),')
        self._emit('"error_count": getattr(self, "_error_count", 0),')
        if soul.memory:
            for f in soul.memory.fields:
                self._emit(f'"{f.name}": self.{f.name},')
        self._dedent()
        self._emit("}")
        if self._delivery_binding(soul):
            self._emit('if _metrics is not None: metrics["queue_depth"] = _metrics.get("queue_depth", metrics["queue_depth"])')
        previous = self._metric_names
        self._metric_names = self._current_memory_fields | {
            "scan_count", "queue_depth", "latency", "error_count", "cycle_count",
        }
        try:
            self._emit(f"return {self._expr_to_python(expression)}")
        finally:
            self._metric_names = previous
        self._dedent()
        self._emit_blank()

    def _emit_mitosis_methods(self, soul: SoulNode) -> None:
        m = soul.mitosis
        self._emit_metric_check(soul, "_mitosis_check", m.trigger)
        if m.retire_trigger is not None:
            self._emit_metric_check(soul, "_retire_check", m.retire_trigger)

        self._emit("@classmethod")
        self._emit("def clone_factory(cls, clone_name: str, clone_tier: str | None, runtime: NousRuntime) -> 'Soul_" + soul.name + "':")
        self._indent()
        self._emit("clone = cls(runtime)")
        self._emit(f"clone.{self._sender_attr} = clone_name")
        if soul.mind:
            self._emit(f'clone.tier = clone_tier or "{soul.mind.tier.value}"')
        self._emit("return clone")
        self._dedent()

    def _emit_block(self, statements: list, soul_name: str, loop_var: str | None = None) -> None:
        outer = self._current_locals.copy()
        if loop_var is not None:
            self._current_locals.add(loop_var)
        self._indent()
        if not statements:
            self._emit("pass")
        for stmt in statements:
            self._emit_statement(stmt, soul_name)
        self._dedent()
        self._current_locals = outer

    def _emit_statement(self, stmt: Any, soul_name: str) -> None:  # dream_cache_inject
        if isinstance(stmt, LetNode):
            value = stmt.value
            if isinstance(value, dict):
                kind = value.get("kind", "")
                if kind == "listen":
                    src_soul = value.get("soul", "")
                    msg_type = value.get("type", "")
                    channel = f"{src_soul}_{msg_type}"
                    if value.get("world"):
                        channel = self._cross_channel(value)
                        first = self._find_soul(soul_name).instinct.statements[0]
                        if stmt is not first:
                            raise ValueError("Cross-world listen must lead the instinct")
                    self._emit(f'{stmt.name} = await self._runtime.channels.receive("{channel}")')
                    return
                elif kind == "resonate":
                    query = value.get("query", "")
                    is_dynamic = value.get("is_dynamic", False)
                    if is_dynamic:
                        query_expr = self._expr_to_python(query)
                        self._emit(f"{stmt.name} = _noesis_engine.think(str({query_expr}))")
                    else:
                        self._emit(f'{stmt.name} = _noesis_engine.think("{query}")')
                    gf = value.get("guard_field")
                    gt = value.get("guard_threshold")
                    if gf and gt is not None:
                        self._emit(f"if {stmt.name}.{gf} < {gt}:")
                        self._emit("    pass")
                    return
                elif kind == "sense_call":
                    tool = value.get("tool", "unknown")
                    args = value.get("args", {})
                    if tool in ("check_dream_cache", "dream_cache"):
                        args["soul"] = f'"{soul_name}"'
                    args_str = self._sense_args_to_python(args)
                    self._emit(f'{stmt.name} = await self._sense("{tool}", {args_str})')
                    return
            self._current_locals.add(stmt.name)
            self._emit(f"{stmt.name} = {self._expr_to_python(value)}")

        elif isinstance(stmt, RememberNode):
            # __codegen_memory_wrap_v1__
            val = self._expr_to_python(stmt.value)
            _replay_on = getattr(self, "_replay_on", False)
            if self._policies_on:
                self._emit_asked_memory_write(stmt, val, soul_name)
                return
            if _replay_on:
                self._emit(f"_old_{stmt.name} = self.{stmt.name}")
            if stmt.op == "+=":
                self._emit(f"self.{stmt.name} += {val}")
            else:
                self._emit(f"self.{stmt.name} = {val}")
            if _replay_on:
                self._emit('self._runtime.replay_ctx.record_memory_write(')
                self._indent()
                self._emit(f'"{soul_name}", self.cycle_count, "{stmt.name}",')
                self._emit(f'_old_{stmt.name}, self.{stmt.name},')
                self._dedent()
                self._emit(")")

        elif isinstance(stmt, SpeakNode):
            if stmt.target_world:
                route = (stmt.target_world, soul_name, stmt.message_type)
                self._cross_outputs.add(route)
                args = self._kv_to_python(stmt.args, stmt.message_type)
                self._emit(f"await self._runtime.channels.send_cross({route!r}, {stmt.message_type}({args}))")
                return
            else:
                channel = f"{soul_name}_{stmt.message_type}"
            args_str = self._kv_to_python(stmt.args, stmt.message_type)
            self._emit(f'await self._runtime.channels.send("{channel}", {stmt.message_type}({args_str}))')

        elif isinstance(stmt, GuardNode):
            cond = self._expr_to_python(stmt.condition)
            self._emit(f"if not ({cond}):")
            self._indent()
            if stmt.else_action is not None:  # __session85_guard_else_codegen_v1__
                self._emit_statement(stmt.else_action, soul_name)
            self._emit("return")
            self._dedent()

        elif isinstance(stmt, SenseCallNode):
            args_str = self._sense_args_to_python(stmt.args)
            if stmt.tool_name in ("check_dream_cache", "dream_cache"):
                if args_str:
                    args_str = f'soul="{soul_name}", {args_str}'
                else:
                    args_str = f'soul="{soul_name}"'
            if stmt.bind_name:
                self._current_locals.add(stmt.bind_name)
                self._emit(f'{stmt.bind_name} = await self._sense("{stmt.tool_name}", {args_str})')
            else:
                self._emit(f'await self._sense("{stmt.tool_name}", {args_str})')

        elif isinstance(stmt, SleepNode):
            self._emit(f"await asyncio.sleep({duration_seconds(stmt.duration)})")

        elif isinstance(stmt, IfNode):
            cond = self._expr_to_python(stmt.condition)
            self._emit(f"if {cond}:")
            self._emit_block(stmt.then_body, soul_name)
            if stmt.else_body:
                self._emit("else:")
                self._emit_block(stmt.else_body, soul_name)

        elif isinstance(stmt, ForNode):
            iterable = self._expr_to_python(stmt.iterable)
            self._emit(f"for {stmt.var_name} in {iterable}:")
            self._emit_block(stmt.body, soul_name, stmt.var_name)

        elif isinstance(stmt, dict):
            kind = stmt.get("kind", "")
            if kind in ("method_call", "func_call"):
                self._emit(self._expr_to_python(stmt))

    def _emit_heal_action(self, action: HealActionNode) -> None:
        if action.strategy == HealStrategy.RETRY:
            max_r = action.params.get("max", 1)
            backoff = action.params.get("backoff", "fixed")
            self._emit("_recovered = None")  # __s523_retry_exhausted_v1__
            self._emit(f"for _retry in range({max_r}):")
            self._indent()
            if backoff == "exponential":
                self._emit("await asyncio.sleep(2 ** _retry)")
            else:
                self._emit("await asyncio.sleep(1)")
            self._emit("try:")
            self._indent()
            self._emit("await self.instinct()")
            self._emit("_recovered = True")
            self._emit("break")
            self._dedent()
            self._emit("except Exception:")
            self._indent()
            self._emit("continue")
            self._dedent()
            self._dedent()
        elif action.strategy == HealStrategy.LOWER:
            param = action.params.get("param", "")
            delta = action.params.get("delta", 0)
            self._emit(f"self.dna_{param} = max(0, self.dna_{param} - {self._value_to_python(delta)})")
            self._emit(f"log.info(f'{{self.name}}: lowered {param} to {{self.dna_{param}}}')")
        elif action.strategy == HealStrategy.RAISE:
            param = action.params.get("param", "")
            delta = action.params.get("delta", 0)
            self._emit(f"self.dna_{param} += {self._value_to_python(delta)}")
        elif action.strategy == HealStrategy.HIBERNATE:
            self._emit("log.info(f'{self.name}: hibernating until next cycle')")
            self._emit("await asyncio.sleep(HEARTBEAT_SECONDS)")
        elif action.strategy == HealStrategy.FALLBACK:
            target = action.params.get("target", "")
            self._emit(f"log.info(f'{{self.name}}: falling back to {target}')")
        elif action.strategy == HealStrategy.SLEEP:
            if "duration" in action.params:
                delay = str(duration_seconds(action.params["duration"]))
            else:
                delay = f"HEARTBEAT_SECONDS * {action.params['cycles']}"
            self._emit(f"await asyncio.sleep({delay})")
        elif action.strategy == HealStrategy.ALERT:
            channel = action.params.get("channel", "")
            self._emit(f"log.warning(f'{{self.name}}: ALERT sent to {channel}')")


    def _emit_replay_config_block(self) -> None:
        """Emit `_replay_config = SimpleNamespace(...)` block.
        Only called when self._replay_on is True.
        The emitted object is duck-typed by NousRuntime._build_replay_ctx."""
        r = self.program.world.replay
        path_literal = "None" if r.path is None else repr(r.path)
        capture_literal = repr(list(r.capture))
        self._emit("# ═══ Deterministic Replay Config ═══")
        self._emit("_replay_config = _ReplaySimpleNamespace(")
        self._indent()
        self._emit(f"enabled={bool(r.enabled)!r},")
        self._emit(f"mode={r.mode!r},")
        self._emit(f"store_type={getattr(r, 'store_type', 'jsonl')!r},")
        self._emit(f"path={path_literal},")
        self._emit(f"fsync={r.fsync!r},")
        self._emit(f"seed_base={int(r.seed_base)},")
        self._emit(f"capture={capture_literal},")
        self._dedent()
        self._emit(")")
        self._emit_blank()

    def _emit_build_runtime(self) -> None:
        self._emit_blank()
        self._emit("# ═══ Runtime Builder ═══")
        self._emit_blank()
        self._emit("def build_runtime() -> NousRuntime:")
        self._indent()
        world_name = self.program.world.name if self.program.world else "Unknown"
        self._emit(f'"""Build event-driven runtime for {world_name}"""')
        if getattr(self, "_replay_on", False):
            self._emit_replay_config_block()
        self._emit("rt = NousRuntime(")
        self._indent()
        self._emit(f'world_name="{world_name}",')
        self._emit("heartbeat_seconds=HEARTBEAT_SECONDS,")
        self._emit("cost_ceiling=COST_CEILING,")
        if getattr(self, "_replay_on", False):
            self._emit("replay_config=_replay_config,")
        self._dedent()
        self._emit(")")
        contracts = tuple(
            (msg.name, tuple(
                (field.name, field.type_expr,
                 None if field.default is None else self._value_to_python(field.default))
                for field in msg.fields
            ))
            for msg in sorted(self.program.messages, key=lambda msg: msg.name)
        )
        self._emit(f"rt._message_contracts = {contracts!r}")
        if self._cross_outputs:
            self._emit(f"rt._cross_outputs = {tuple(sorted(self._cross_outputs))!r}")
        self._emit_custom_sense_registration()
        has_telemetry = self.program.world and self.program.world.telemetry and self.program.world.telemetry.enabled
        if has_telemetry:
            t = self.program.world.telemetry
            self._emit_blank()
            self._emit("# ═══ Telemetry Engine ═══")
            endpoint_str = f'"{t.endpoint}"' if t.endpoint else "None"
            self._emit("_telemetry = TelemetryEngine(TelemetryConfig(")
            self._indent()
            self._emit("enabled=True,")
            self._emit(f'exporter="{t.exporter}",')
            self._emit(f"endpoint={endpoint_str},")
            self._emit(f"sample_rate={t.sample_rate},")
            self._emit(f"trace_senses={t.trace_senses},")
            self._emit(f"trace_llm={t.trace_llm},")
            self._emit(f"buffer_size={t.buffer_size},")
            self._dedent()
            self._emit("))")
            self._emit("rt._telemetry_engine = _telemetry")
        self._emit_blank()

        wake_channels: dict[str, str] = {}
        for soul in self.program.souls:
            sname = soul.name
            is_listener = sname in self._listeners
            wake = "SoulWakeStrategy.LISTENER" if is_listener else "SoulWakeStrategy.HEARTBEAT"
            tier = f'"{soul.mind.tier.value}"' if soul.mind else '"Tier1"'

            listen_ch = "None"
            if is_listener:
                sources = self._incoming.get(sname, [])
                if sources:
                    first_src = sources[0]
                    first_src_soul = self._find_soul(first_src)
                    if first_src_soul and first_src_soul.instinct:
                        msg_type = self._find_speak_type(first_src_soul)
                        if msg_type:
                            listen_ch = f'"{first_src}_{msg_type}"'

            if sname in self._cross_inputs:
                listen_ch = repr(self._cross_inputs[sname])
            wake_channels[sname] = listen_ch
            self._emit(f"_soul_{sname.lower()} = Soul_{sname}(rt)")
            self._emit("rt.add_soul(SoulRunner(")
            self._indent()
            self._emit(f'name="{sname}",')
            self._emit(f"wake_strategy={wake},")
            self._emit(f"instinct_fn=_soul_{sname.lower()}.instinct,")
            if self._delivery_binding(soul):
                self._emit(f"delivery_fn=_soul_{sname.lower()}._deliver,")
            self._emit(f"heal_fn=_soul_{sname.lower()}.heal,")
            self._emit(f"listen_channel={listen_ch},")
            self._emit("heartbeat_seconds=HEARTBEAT_SECONDS,")
            self._emit(f"tier={tier},")
            self._emit('model="' + (soul.mind.model if soul.mind else "unknown") + '",')  # __s365_p3_emit_model_a_v1__
            self._dedent()
            self._emit("))")
            self._emit_blank()

        has_mitosis = any(s.mitosis for s in self.program.souls)
        if has_mitosis:
            self._emit_blank()
            self._emit("# ═══ Mitosis Engine ═══")
            self._emit("mitosis = MitosisEngine(rt, check_interval=HEARTBEAT_SECONDS / 3)")
            for soul in self.program.souls:
                if soul.mitosis:
                    m = soul.mitosis
                    sn = soul.name
                    cooldown_s = self._duration_to_seconds(m.cooldown)
                    tier_str = f'"{m.clone_tier}"' if m.clone_tier else "None"
                    self._emit("mitosis.register(")
                    self._indent()
                    self._emit(f'"{sn}",')
                    self._emit("MitosisConfig(")
                    self._indent()
                    self._emit(f"trigger_fn=_soul_{sn.lower()}._mitosis_check,")
                    self._emit('trigger_expr="",')
                    self._emit(f"max_clones={m.max_clones},")
                    self._emit(f"cooldown_seconds={cooldown_s},")
                    self._emit(f"clone_tier={tier_str},")
                    self._emit(f"verify={m.verify},")
                    self._dedent()
                    self._emit("),")
                    self._emit(f"clone_factory=lambda name, tier, parent=_soul_{sn.lower()}: Soul_{sn}.clone_factory(name, tier, parent._runtime),")
                    self._emit(f"listen_channel={wake_channels[sn]},")
                    self._dedent()
                    self._emit(")")
                    if m.retire_trigger is not None:
                        retire_cd = self._duration_to_seconds(m.retire_cooldown)
                        self._emit(f"mitosis._configs[\"{sn}\"].retire_trigger_fn = _soul_{sn.lower()}._retire_check")
                        self._emit(f"mitosis._configs[\"{sn}\"].retire_cooldown_seconds = {retire_cd}")
                        self._emit(f"mitosis._configs[\"{sn}\"].min_clones = {m.min_clones}")
            self._emit("rt._mitosis_engine = mitosis")
            self._emit_blank()

        has_dream = any(s.dream_system for s in self.program.souls)
        if has_dream:
            self._emit_blank()
            self._emit("# ═══ Dream Engine ═══")
            self._emit("dream = DreamEngine(rt)")
            for soul in self.program.souls:
                if soul.dream_system:
                    ds = soul.dream_system
                    sn = soul.name
                    dm_model = ds.dream_mind.model if ds.dream_mind else "deepseek-v4-flash"
                    dm_tier = ds.dream_mind.tier.value if ds.dream_mind else "Tier1"
                    self._emit("dream.register(")
                    self._indent()
                    self._emit(f'"{sn}",')
                    self._emit("DreamConfig(")
                    self._indent()
                    self._emit(f"enabled={ds.enabled},")
                    self._emit(f"trigger_idle_sec={ds.trigger_idle_sec},")
                    self._emit(f'dream_mind_model="{dm_model}",')
                    self._emit(f'dream_mind_tier="{dm_tier}",')
                    self._emit(f"max_cache={ds.max_cache},")
                    self._emit(f"speculation_depth={ds.speculation_depth},")
                    self._dedent()
                    self._emit("),")
                    self._dedent()
                    self._emit(")")
            self._emit("rt._dream_engine = dream")
            self._emit("")
            self._emit("async def dream_cache_sense(**kwargs):")
            self._emit("    soul_name = kwargs.get('soul', '')")
            self._emit("    query = kwargs.get('query', '')")
            self._emit("    if not dream or not soul_name:")
            self._emit("        return None")
            self._emit("    insight = dream.check_cache(soul_name, query)")
            self._emit("    if insight:")
            self._emit("        return insight.precomputed_result")
            self._emit("    return None")
            self._emit("rt.sense_executor.register_tool('dream_cache', dream_cache_sense)")
            self._emit_blank()

        has_immune = any(s.immune_system for s in self.program.souls)
        if has_immune:
            self._emit_blank()
            self._emit("# ═══ Immune Engine ═══")
            self._emit("immune = ImmuneEngine(rt)")
            for soul in self.program.souls:
                if soul.immune_system:
                    im = soul.immune_system
                    sn = soul.name
                    self._emit("immune.register(")
                    self._indent()
                    self._emit(f'"{sn}",')
                    self._emit("ImmuneConfig(")
                    self._indent()
                    self._emit(f"adaptive_recovery={im.adaptive_recovery},")
                    self._emit(f"share_with_clones={im.share_with_clones},")
                    lifespan_s = self._duration_to_seconds(im.antibody_lifespan)
                    self._emit(f"antibody_lifespan_seconds={lifespan_s},")
                    self._dedent()
                    self._emit("),")
                    self._dedent()
                    self._emit(")")
            self._emit("rt._immune_engine = immune")
            self._emit_blank()

        # __intervention_codegen_v1__
        self._emit_intervention_wiring()
        self._emit("return rt")
        self._dedent()

    def _emit_build_distributed_runtime(self) -> None:
        self._emit_blank()
        self._emit("# ═══ Topology ═══")
        self._emit_blank()
        self._emit("TOPOLOGY = [")
        self._indent()
        speak_map: dict[str, str] = {}
        for soul in self.program.souls:
            msg_type = self._find_speak_type(soul)
            if msg_type:
                speak_map[soul.name] = f"{soul.name}_{msg_type}"
        for srv in self.program.topology.servers:
            self._emit(f'{{"name": "{srv.name}", "host": "{srv.host}", "port": {srv.port}, "souls": {srv.souls}}},')
        self._dedent()
        self._emit("]")
        self._emit_blank()
        speak_dict_str = ", ".join(f'"{k}": "{v}"' for k, v in speak_map.items())
        self._emit(f"SPEAK_CHANNELS = {{{speak_dict_str}}}")
        routes_str = ", ".join(f'("{src}", "{tgt}")' for src, tgt in self._routes)
        self._emit(f"ROUTES = [{routes_str}]")
        self._emit_blank()

        self._emit_blank()
        self._emit("# ═══ Runtime Builder ═══")
        self._emit_blank()
        self._emit("def build_runtime(node_name: str = \"\") -> NousRuntime:")
        self._indent()
        world_name = self.program.world.name if self.program.world else "Unknown"
        self._emit(f'"""Build runtime for {world_name} — auto-selects distributed if topology present."""')
        self._emit("if not node_name:")
        self._indent()
        self._emit("import sys, os")
        self._emit("node_name = os.environ.get(\"NOUS_NODE\", \"\")")
        self._emit("for arg in sys.argv:")
        self._indent()
        self._emit("if arg.startswith(\"--node=\"):")
        self._indent()
        self._emit("node_name = arg.split(\"=\", 1)[1]")
        self._dedent()
        self._dedent()
        self._dedent()
        self._emit_blank()
        self._emit("node_info = None")
        self._emit("for n in TOPOLOGY:")
        self._indent()
        self._emit("if n[\"name\"] == node_name:")
        self._indent()
        self._emit("node_info = n")
        self._emit("break")
        self._dedent()
        self._dedent()
        self._emit_blank()
        self._emit("if node_info:")
        self._indent()
        self._emit("rt = DistributedRuntime(")
        self._indent()
        self._emit(f'world_name="{world_name}",')
        self._emit("heartbeat_seconds=HEARTBEAT_SECONDS,")
        self._emit("cost_ceiling=COST_CEILING,")
        self._emit("node_name=node_name,")
        self._emit('node_host=node_info["host"],')
        self._emit('node_port=node_info["port"],')
        self._emit("topology=TOPOLOGY,")
        self._emit('local_souls=node_info["souls"],')
        self._dedent()
        self._emit(")")
        self._emit("rt.set_route_map(ROUTES, SPEAK_CHANNELS)")
        self._emit("local_set = set(node_info[\"souls\"])")
        self._dedent()
        self._emit("else:")
        self._indent()
        self._emit("rt = NousRuntime(")
        self._indent()
        self._emit(f'world_name="{world_name}",')
        self._emit("heartbeat_seconds=HEARTBEAT_SECONDS,")
        self._emit("cost_ceiling=COST_CEILING,")
        self._dedent()
        self._emit(")")
        has_telemetry = self.program.world and self.program.world.telemetry and self.program.world.telemetry.enabled
        if has_telemetry:
            t = self.program.world.telemetry
            self._emit_blank()
            self._emit("# ═══ Telemetry Engine ═══")
            endpoint_str = f'"{t.endpoint}"' if t.endpoint else "None"
            self._emit("_telemetry = TelemetryEngine(TelemetryConfig(")
            self._indent()
            self._emit("enabled=True,")
            self._emit(f'exporter="{t.exporter}",')
            self._emit(f"endpoint={endpoint_str},")
            self._emit(f"sample_rate={t.sample_rate},")
            self._emit(f"trace_senses={t.trace_senses},")
            self._emit(f"trace_llm={t.trace_llm},")
            self._emit(f"buffer_size={t.buffer_size},")
            self._dedent()
            self._emit("))")
            self._emit("rt._telemetry_engine = _telemetry")
        self._emit("local_set = None")
        self._dedent()
        self._emit_blank()

        for soul in self.program.souls:
            sname = soul.name
            is_listener = sname in self._listeners
            wake = "SoulWakeStrategy.LISTENER" if is_listener else "SoulWakeStrategy.HEARTBEAT"
            tier = f'"{soul.mind.tier.value}"' if soul.mind else '"Tier1"'

            listen_ch = "None"
            if is_listener:
                sources = self._incoming.get(sname, [])
                if sources:
                    first_src = sources[0]
                    first_src_soul = self._find_soul(first_src)
                    if first_src_soul and first_src_soul.instinct:
                        msg_type = self._find_speak_type(first_src_soul)
                        if msg_type:
                            listen_ch = f'"{first_src}_{msg_type}"'

            self._emit(f"if local_set is None or \"{sname}\" in local_set:")
            self._indent()
            self._emit(f"_soul_{sname.lower()} = Soul_{sname}(rt)")
            self._emit("rt.add_soul(SoulRunner(")
            self._indent()
            self._emit(f'name="{sname}",')
            self._emit(f"wake_strategy={wake},")
            self._emit(f"instinct_fn=_soul_{sname.lower()}.instinct,")
            self._emit(f"heal_fn=_soul_{sname.lower()}.heal,")
            self._emit(f"listen_channel={listen_ch},")
            self._emit("heartbeat_seconds=HEARTBEAT_SECONDS,")
            self._emit(f"tier={tier},")
            self._emit('model="' + (soul.mind.model if soul.mind else "unknown") + '",')  # __s365_p3_emit_model_b_v1__
            self._dedent()
            self._emit("))")
            self._dedent()
            self._emit_blank()

        # __intervention_codegen_v1__
        self._emit_intervention_wiring()
        self._emit("return rt")
        self._dedent()

    def _find_soul(self, name: str) -> SoulNode | None:
        for s in self.program.souls:
            if s.name == name:
                return s
        return None

    def _find_speak_type(self, soul: SoulNode) -> str | None:
        if not soul.instinct:
            return None
        for stmt in soul.instinct.statements:
            if isinstance(stmt, SpeakNode):
                return stmt.message_type
            if isinstance(stmt, IfNode):
                for s in stmt.then_body:
                    if isinstance(s, SpeakNode):
                        return s.message_type
                for s in stmt.else_body:
                    if isinstance(s, SpeakNode):
                        return s.message_type
            if isinstance(stmt, ForNode):
                for s in stmt.body:
                    if isinstance(s, SpeakNode):
                        return s.message_type
        # Preserve existing routes. Infer a deeper route only for one local message type.
        pending = list(soul.instinct.statements)
        local_types: set[str] = set()
        while pending:
            node = pending.pop()
            if isinstance(node, SpeakNode) and not node.target_world:
                local_types.add(node.message_type)
            elif isinstance(node, IfNode):
                pending.extend(node.then_body)
                pending.extend(node.else_body)
            elif isinstance(node, ForNode):
                pending.extend(node.body)
        return next(iter(local_types)) if len(local_types) == 1 else None

    def _emit_main(self) -> None:
        self._emit_blank()
        self._emit_blank()
        self._emit('if __name__ == "__main__":')
        self._indent()
        self._emit("logging.basicConfig(")
        self._indent()
        self._emit("level=logging.INFO,")
        self._emit("format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',")
        self._emit("datefmt='%H:%M:%S',")
        self._dedent()
        self._emit(")")
        self._emit("rt = build_runtime()")
        self._emit("asyncio.run(rt.run())")
        self._dedent()

    def _expr_to_python(self, expr: Any) -> str:
        if expr is None:
            return "None"
        if isinstance(expr, bool):
            return str(expr)
        if isinstance(expr, (int, float)):
            return str(expr)
        if isinstance(expr, str):
            if expr in self._metric_names:
                return f'metrics.get("{expr}", 0)'
            if expr == "self":
                return "self"
            if expr == "now()":
                self._uses_clock = True
                return "time.time()"
            if expr.startswith('"') or expr.startswith("'"):
                return expr
            if expr.replace("_", "").replace(".", "").isalnum() and expr[0:1].isalpha():
                # Prefix with self. if it is a memory field and not a local/let binding
                if expr in self._current_memory_fields and expr not in self._current_locals:
                    return f"self.{expr}"
                return expr
            escaped = expr.replace("\\", "\\\\").replace('"', '\\"')
            return f'"{escaped}"'
        if isinstance(expr, list):
            items = ", ".join(self._expr_to_python(i) for i in expr)
            return f"[{items}]"
        if isinstance(expr, dict):
            kind = expr.get("kind", "")
            if kind == "null_literal":  # __session85_null_kind_codegen_v1__
                return "None"
            if kind == "binop":
                op = expr["op"]
                left_is_null = (
                    isinstance(expr["left"], dict)
                    and expr["left"].get("kind") == "null_literal"
                )
                right_is_null = (
                    isinstance(expr["right"], dict)
                    and expr["right"].get("kind") == "null_literal"
                )
                if op in ("==", "!=") and (left_is_null or right_is_null):  # __session85_null_binop_codegen_v1__
                    operand = expr["right"] if left_is_null else expr["left"]
                    other = self._expr_to_python(operand)
                    is_op = "is" if op == "==" else "is not"
                    return f"({other} {is_op} None)"
                left = self._expr_to_python(expr["left"])
                right = self._expr_to_python(expr["right"])
                if op == "&&":
                    op = "and"
                elif op == "||":
                    op = "or"
                return f"({left} {op} {right})"
            elif kind == "not":
                return f"not ({self._expr_to_python(expr['operand'])})"
            elif kind == "neg":
                return f"-({self._expr_to_python(expr['operand'])})"
            elif kind == "attr":
                obj = self._expr_to_python(expr["obj"])
                return f"{obj}.{expr['attr']}"
            elif kind == "method_call":
                obj = self._expr_to_python(expr["obj"])
                args = self._args_to_python(expr.get("args", {}))
                return f"{obj}.{expr['method']}({args})"
            elif kind == "func_call":
                func = self._expr_to_python(expr["func"])
                args = self._args_to_python(expr.get("args", {}))
                return f"{func}({args})"
            elif kind == "world_ref":
                return self._world_config_literal(expr.get("path", ""))
            elif kind == "soul_field":
                return f'souls["{expr["soul"]}"].{expr["field"]}'
            elif kind == "inline_if":
                cond = self._expr_to_python(expr["condition"])
                then = self._expr_to_python(expr["then"])
                else_ = self._expr_to_python(expr["else"])
                return f"({then} if {cond} else {else_})"
            elif kind == "message_construct":
                msg_type = expr.get("type", "")
                args = self._kv_to_python(expr.get("args", {}), msg_type)
                return f"{msg_type}({args})"
            elif kind == "listen":
                if expr.get("world"):
                    raise ValueError("Cross-world listen must lead the instinct")
                channel = f"{expr['soul']}_{expr['type']}"
                return f'await self._runtime.channels.receive("{channel}")'
            elif kind == "sense_call":
                tool = expr.get("tool", "")
                args = self._sense_args_to_python(expr.get("args", {}))
                return f'await self._sense("{tool}", {args})'
            else:
                return str(expr)
        return str(expr)

    def _world_config_literal(self, path: str) -> str:
        prefix, _, key = path.partition(".")
        if prefix != "config" or not key or "." in key:
            raise CodegenSemanticError(f"Unsupported world_config reference: world.{path}")
        config = self.program.world.config if self.program.world else {}
        if key not in config:
            raise CodegenSemanticError(f"Missing world_config key: {key}")
        value = config[key]
        if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"':
            return repr(value[1:-1])
        if type(value) in (int, bool) or (type(value) is float and math.isfinite(value)):
            return repr(value)
        raise CodegenSemanticError(f"Expected a scalar literal for world_config key: {key}")

    def _value_to_python(self, val: Any) -> str:
        if val is None:
            return "None"
        if isinstance(val, bool):
            return str(val)
        if isinstance(val, str):
            if val == "now()":
                self._uses_clock = True
                return "time.time()"
            if val.startswith('"'):
                return val
            return f'"{val}"'
        if isinstance(val, (int, float)):
            return str(val)
        if isinstance(val, list):
            items = ", ".join(self._value_to_python(i) for i in val)
            return f"[{items}]"
        if isinstance(val, dict):
            return self._expr_to_python(val)
        return str(val)

    def _args_to_python(self, args: Any) -> str:
        if not args:
            return ""
        if isinstance(args, dict):
            parts = []
            for k, v in args.items():
                if k.startswith("_pos_"):
                    parts.append(self._expr_to_python(v))
                else:
                    parts.append(f"{k}={self._expr_to_python(v)}")
            return ", ".join(parts)
        return str(args)

    def _sense_args_to_python(self, args: Any) -> str:
        if not args:
            return ""
        if isinstance(args, dict):
            parts = []
            for k, v in args.items():
                if k.startswith("_pos_"):
                    parts.append(f"_pos_{k.split('_')[-1]}={self._expr_to_python(v)}")
                else:
                    parts.append(f"{k}={self._expr_to_python(v)}")
            return ", ".join(parts)
        return str(args)

    def _message_value(self, value: Any, expected: str) -> str:
        expected = expected.removesuffix("?")
        depth = 0
        while expected.startswith("[") and expected.endswith("]"):
            depth += 1
            expected = expected[1:-1].removesuffix("?")
        if expected != "SoulRef":
            return self._expr_to_python(value)
        if depth == 0 and value == "self":
            return f"self.{self._sender_attr}"
        self._needs_sender_ref = True
        expr = self._expr_to_python(value)
        return f"_nous_sender_ref({expr}, self, self.{self._sender_attr}, {depth})"

    def _kv_to_python(self, kv: Any, message_type: str) -> str:
        if not kv:
            return ""
        if isinstance(kv, dict):
            fields = self._message_fields.get(message_type, {})
            parts = []
            for k, v in kv.items():
                expr = self._message_value(v, fields.get(k, ""))
                parts.append(f"{k}={expr}")
            return ", ".join(parts)
        return str(kv)

    def _type_to_python(self, type_expr: str) -> str:
        if type_expr.endswith("?"):
            inner = self._type_to_python(type_expr[:-1])
            if "SoulRef" in type_expr:
                return f"{inner} | None"
            self._typing_names.add("Optional")
            return f"Optional[{inner}]"
        if type_expr.startswith("[") and type_expr.endswith("]"):
            inner = self._type_to_python(type_expr[1:-1])
            return f"list[{inner}]"
        mapping = {
            "string": "str", "float": "float", "int": "int", "bool": "bool",
            "timestamp": "float", "duration": "float", "currency": "float",
            "SoulRef": "str", "ToolRef": "str",
        }
        if type_expr == "Any":
            self._typing_names.add("Any")
        return mapping.get(type_expr, type_expr)

    def _duration_to_seconds(self, duration: str) -> int | float:
        return duration_seconds(duration)

    def _emit_asked_memory_write(self, stmt: Any, val: str, soul_name: str) -> None:
        """The policies see the new value before the field holds it. The sum
        of += is taken on a copy for them; the write itself stays +=, so a
        list keeps its identity.  # __s525_ask_before_write_v1__"""
        name = stmt.name
        if stmt.op == "+=":
            self._emit(f"_add_{name} = {val}")
            self._emit(f"_new_{name} = _nous_copy(self.{name})")
            self._emit(f"_new_{name} += _add_{name}")
        else:
            self._emit(f"_new_{name} = {val}")
        self._emit("self._runtime.replay_ctx.record_memory_write(")
        self._indent()
        self._emit(f'"{soul_name}", self.cycle_count, "{name}",')
        self._emit(f"self.{name}, _new_{name},")
        self._dedent()
        self._emit(")")
        if stmt.op == "+=":
            self._emit(f"self.{name} += _add_{name}")
        else:
            self._emit(f"self.{name} = _new_{name}")

    # __codegen_policy_v1__
    def _emit_policy_constants(self) -> None:
        world = self.program.world
        if world is None:
            return
        policies = getattr(world, "policies", None) or []
        if not policies:
            return

        self._emit("# \xe2\x95\x90\xe2\x95\x90\xe2\x95\x90 Governance Policies (Phase G Layer 2) \xe2\x95\x90\xe2\x95\x90\xe2\x95\x90")
        self._emit("from copy import copy as _nous_copy")
        self._emit("from risk_engine import RiskRule")
        self._emit_blank()
        self._emit("_POLICIES: list[RiskRule] = [")
        self._indent()

        saved_mem: set[str] = self._current_memory_fields
        saved_loc: set[str] = self._current_locals
        self._current_memory_fields = set()
        self._current_locals = set()

        for policy in policies:
            predicate: str = self._expr_to_python(policy.signal)
            kind_filter: tuple[str, ...] = (policy.kind,) if policy.kind else ()
            name_lit: str = self._py_string(policy.name)
            desc_lit: str = self._py_string(policy.description or "")
            pred_lit: str = self._py_string(predicate)
            self._emit("RiskRule(")
            self._indent()
            self._emit(f"name={name_lit},")
            self._emit(f"description={desc_lit},")
            self._emit(f"kind_filter={kind_filter!r},")
            self._emit(f"predicate={pred_lit},")
            self._emit(f"weight={float(policy.weight)!r},")
            self._emit(f"window={int(policy.window)!r},")
            self._emit(f"action={self._py_string(policy.action)},")
            self._emit("),")
            self._dedent()

        self._current_memory_fields = saved_mem
        self._current_locals = saved_loc

        self._dedent()
        self._emit("]")
        self._emit_blank()
        self._emit("_POLICY_ACTIONS: dict[str, str] = {")
        self._indent()
        for policy in policies:
            name_lit2: str = self._py_string(policy.name)
            action_lit: str = self._py_string(policy.action)
            self._emit(f"{name_lit2}: {action_lit},")
        self._dedent()
        self._emit("}")
        self._emit_blank()
        # __intervention_codegen_v1__
        self._emit("from intervention import InterventionEngine")
        # __inject_message_codegen_v1__
        inject_policies = [p for p in policies if p.action == "inject_message"]
        if inject_policies:
            self._emit("_POLICY_INJECT_CONFIGS: dict[str, dict] = {")
            self._indent()
            for p in policies:
                if p.action == "inject_message":
                    role = getattr(p, "inject_as", None) or "system"
                    msg = getattr(p, "message", None) or ""
                    name_lit = self._py_string(p.name)
                    self._emit(f"{name_lit}: {{\"role\": {self._py_string(role)}, \"content\": {self._py_string(msg)}}},")
            self._dedent()
            self._emit("}")
            self._emit_blank()
            self._emit("_INTERVENTION_ENGINE = InterventionEngine(_POLICIES, _POLICY_ACTIONS, _POLICY_INJECT_CONFIGS)")
        else:
            self._emit("_INTERVENTION_ENGINE = InterventionEngine(_POLICIES, _POLICY_ACTIONS)")
        self._emit_blank()

    # __intervention_codegen_v1__
    def _emit_intervention_wiring(self) -> None:
        """Emit policies-guarded wiring block. No-op when no policies exist.
        A runtime that cannot take the engine raises here: a program that
        declares policies does not start without them."""
        world = self.program.world
        if world is None:
            return
        policies = getattr(world, "policies", None) or []
        if not policies:
            return
        self._emit("if _POLICIES:")
        self._indent()
        self._emit("rt.replay_ctx.set_intervention_engine(_INTERVENTION_ENGINE)")
        self._dedent()

    def _py_string(self, value: str) -> str:
        escaped: str = value.replace("\\", "\\\\").replace("\"", "\\\"")
        return f'"{escaped}"'


def policy_engine(program: NousProgram) -> Any:
    """The InterventionEngine of a program's policies, None without any: the
    rules a generated module declares, for a runner that generates none.
    # __s525_policy_engine_v1__"""
    policies = getattr(program.world, "policies", None) or []
    if not policies:
        return None
    from intervention import InterventionEngine
    from risk_engine import RiskRule
    gen = NousCodeGen(program)
    gen._current_memory_fields = set()
    gen._current_locals = set()
    rules = [RiskRule(
        name=p.name, description=p.description or "",
        kind_filter=(p.kind,) if p.kind else (),
        predicate=gen._expr_to_python(p.signal), weight=float(p.weight),
        window=int(p.window), action=p.action) for p in policies]
    inject = {p.name: {"role": getattr(p, "inject_as", None) or "system",
                       "content": getattr(p, "message", None) or ""}
              for p in policies if p.action == "inject_message"}
    return InterventionEngine(rules, {p.name: p.action for p in policies}, inject)


def generate_python(program: NousProgram, node_filter: str | None = None) -> str:
    gen = NousCodeGen(program)
    return gen.generate(node_filter=node_filter)


class CodegenSemanticError(Exception):  # __session85_undefined_gate_codegen_v1__
    pass


def undefined_name_gate_available() -> bool:  # __s497_w1_gate_skip_honest_v1__
    try:
        import pyflakes.api as api
    except ModuleNotFoundError:
        return False
    return callable(getattr(api, "check", None))


def check_undefined_names(
    code: str, filename: str = "<generated>", *, required: bool = False
) -> list[tuple[int, str, str]]:
    try:  # __session85_gate_optional_pyflakes_v1__
        import pyflakes.api as _pf_api
        import pyflakes.messages as _pf_msg
    except ModuleNotFoundError as exc:
        if required:
            raise CodegenSemanticError(
                "Undefined-name check unavailable. Install Pyflakes with pip install 'nous-lang[hot]' before using hot reload."
            ) from exc
        import logging as _logging
        _logging.getLogger("nous.codegen").info(
            "undefined-name gate skipped: pyflakes not installed (dev/release-only dependency)"
        )
        return []

    findings: list[tuple[int, str, str]] = []

    class _UndefReporter:
        def unexpectedError(self, fn: str, msg: str) -> None:
            if required:
                raise CodegenSemanticError(f"Pyflakes could not check {fn}: {msg}")
            return None

        def syntaxError(self, fn: str, msg: str, lineno: int, offset: int, text: str) -> None:
            if required:
                raise CodegenSemanticError(f"Generated Python syntax error at line {lineno}: {msg}")
            return None

        def flake(self, message: Any) -> None:
            if isinstance(message, (_pf_msg.UndefinedName, _pf_msg.UndefinedLocal)):
                name = message.message_args[0] if message.message_args else "?"
                findings.append((message.lineno, str(name), type(message).__name__))

    _pf_api.check(code, filename, _UndefReporter())
    findings.sort()
    return findings


def assert_no_undefined_names(
    code: str, filename: str = "<generated>", *, required: bool = False
) -> None:
    findings = check_undefined_names(code, filename, required=required)
    if findings:
        first_line, first_name, _cls = findings[0]
        detail = ", ".join(f"{n} (line {ln})" for (ln, n, _c) in findings)
        raise CodegenSemanticError(
            f"undefined name {first_name!r} at line {first_line}: "
            f"generated module references {len(findings)} undefined name(s): {detail}"
        )
