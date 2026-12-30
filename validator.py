"""
NOUS Law Validator — Νόμος (Nomos)
===================================
Traverses the Living AST and enforces constitutional laws.
Violations at this stage are compile-time errors.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ast_nodes import (
    NousProgram, SoulNode, RouteNode, MatchRouteNode, FanInNode, FanOutNode,
    FeedbackNode, LetNode, SpeakNode, IfNode, ForNode,
)


@dataclass
class ValidationError:
    severity: str
    code: str
    message: str
    location: str = ""

    def __str__(self) -> str:
        prefix = f"[{self.severity}] {self.code}"
        if self.location:
            prefix += f" @ {self.location}"
        return f"{prefix}: {self.message}"


@dataclass
class ValidationResult:
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def error(self, code: str, message: str, location: str = "") -> None:
        self.errors.append(ValidationError("ERROR", code, message, location))

    def warn(self, code: str, message: str, location: str = "") -> None:
        self.warnings.append(ValidationError("WARN", code, message, location))

    def summary(self) -> str:
        lines = []
        for e in self.errors:
            lines.append(str(e))
        for w in self.warnings:
            lines.append(str(w))
        status = "PASS" if self.ok else "FAIL"
        lines.append(f"\nValidation {status}: {len(self.errors)} errors, {len(self.warnings)} warnings")
        return "\n".join(lines)


class NousValidator:
    """Validates a NousProgram against its world laws and structural rules."""

    def __init__(self, program: NousProgram) -> None:
        self.program = program
        self.result = ValidationResult()
        self.soul_names: set[str] = set()
        self.message_names: set[str] = set()
        self.message_fields: dict[str, list[str]] = {}

    def validate(self) -> ValidationResult:
        self._check_world_exists()
        self._check_imports()  # __s523_import_refused_v1__
        self._check_telemetry()
        self._check_policies()
        self._collect_names()
        self._check_souls()
        self._check_nervous_system()
        self._check_evolution()
        self._check_perception()
        self._check_speak_listen_types()
        self._check_nervous_system_cycles()
        self._check_topology_listeners()
        self._check_noesis()
        self._check_custom_senses()
        self._check_replay()
        self._check_sequence_law_events()  # __phase2_stage2_events_validator_v1__
        self._check_gated_action_events()  # __s141_u3_gated_validator_v1__
        self._check_gated_quorum()  # __s153_u2_1_gated_quorum_validator_v1__
        return self.result

    def _check_world_exists(self) -> None:
        if self.program.world is None:
            self.result.error("W001", "No world declaration found. Every .nous file must define exactly one world.")

    def _check_imports(self) -> None:
        for imp in self.program.imports:
            name = imp.path or imp.package
            self.result.error(
                "IMP001",
                f"import '{name}' is not followed here: nothing in it would be compiled. "
                "Put its souls and messages in this file, or build a workspace with nous build.",
                "import",
            )

    def _check_topology_listeners(self) -> None:
        if not (self.program.topology and self.program.topology.servers):
            return
        for soul in self.program.souls:
            if soul.instinct and any(
                isinstance(s, LetNode) and isinstance(s.value, dict) and s.value.get("kind") == "listen"
                for s in soul.instinct.statements
            ):
                self.result.warn(
                    "TP001",
                    f"Soul {soul.name} listens in a program with a topology: "
                    "messages sent to it do not wake it.",
                    f"soul {soul.name}",
                )

    def _collect_names(self) -> None:
        for soul in self.program.souls:
            if soul.name in self.soul_names:
                self.result.error("S001", f"Duplicate soul name: {soul.name}", f"soul {soul.name}")
            self.soul_names.add(soul.name)

        for msg in self.program.messages:
            if msg.name in self.message_names:
                self.result.error("M001", f"Duplicate message name: {msg.name}", f"message {msg.name}")
            self.message_names.add(msg.name)
            self.message_fields[msg.name] = [f.name for f in msg.fields]

    def _check_telemetry(self) -> None:
        if not self.program.world or not self.program.world.telemetry:
            return
        t = self.program.world.telemetry
        loc = "world > telemetry"

        valid_exporters = {"console", "jsonl", "http", "langfuse", "otlp"}
        if t.exporter not in valid_exporters:
            self.result.error("TL001", f"Invalid telemetry exporter: {t.exporter}. Valid: {', '.join(sorted(valid_exporters))}", loc)

        if t.exporter in ("http", "langfuse", "otlp") and not t.endpoint:
            self.result.error("TL002", f"Telemetry exporter '{t.exporter}' requires an endpoint URL.", loc)

        if not (0.0 < t.sample_rate <= 1.0):
            self.result.error("TL003", f"Telemetry sample_rate must be in (0.0, 1.0], got {t.sample_rate}", loc)

        if t.buffer_size < 10:
            self.result.warn("TL004", f"Telemetry buffer_size={t.buffer_size} is very small. Recommended >= 100.", loc)

    def _check_souls(self) -> None:
        for soul in self.program.souls:
            loc = f"soul {soul.name}"

            if soul.mind is None:
                self.result.error("S002", f"Soul {soul.name} has no mind declaration.", loc)

            if soul.heal is None:
                self.result.error("S003", f"Soul {soul.name} has no heal block. Every soul MUST define error recovery.", loc)

            if soul.instinct is None:
                self.result.warn("S004", f"Soul {soul.name} has no instinct block.", loc)

            if not soul.senses:
                self.result.warn("S005", f"Soul {soul.name} has no senses declared.", loc)

            if soul.dna:
                self._check_dna_ranges(soul)

            if soul.consciousness:
                self._check_consciousness(soul)
            if soul.metabolism:
                self._check_metabolism(soul)
            if soul.symbiosis:
                self._check_symbiosis(soul)
            if soul.mitosis:
                self._check_mitosis(soul)

            if soul.immune_system:
                self._check_immune(soul)

            if soul.dream_system:
                self._check_dream(soul)

    def _check_dna_ranges(self, soul: SoulNode) -> None:
        if self.program.world is None or soul.dna is None:
            return

        for gene in soul.dna.genes:
            loc = f"soul {soul.name} > dna > {gene.name}"

            if len(gene.range) < 2:
                self.result.error("D001", f"Gene {gene.name} must have at least 2 range values.", loc)
                continue

            all_numeric = all(isinstance(v, (int, float)) for v in gene.range)
            if all_numeric:
                min_val = min(gene.range)
                max_val = max(gene.range)
                if isinstance(gene.value, (int, float)):
                    if gene.value < min_val or gene.value > max_val:
                        self.result.error("D002", f"Gene {gene.name} value {gene.value} is outside range [{min_val}, {max_val}].", loc)




    def _check_dream(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > dream_system"
        ds = soul.dream_system
        if ds.trigger_idle_sec < 5:
            self.result.error("DR001", f"Dream trigger_idle_sec={ds.trigger_idle_sec} too short (min 5s).", loc)
        if ds.max_cache < 1:
            self.result.error("DR002", "Dream max_cache must be >= 1.", loc)
        if ds.max_cache > 100:
            self.result.warn("DR003", f"Dream max_cache={ds.max_cache} is very large. Memory impact.", loc)
        if ds.speculation_depth < 1 or ds.speculation_depth > 10:
            self.result.warn("DR004", f"Dream speculation_depth={ds.speculation_depth} outside recommended range [1-10].", loc)
        if ds.dream_mind and soul.mind:
            if ds.dream_mind.tier == soul.mind.tier:
                self.result.warn("DR005", "Dream mind uses same tier as primary mind. Use a cheaper tier for dreams.", loc)

    def _check_immune(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > immune_system"
        im = soul.immune_system

        if im.adaptive_recovery and soul.heal is None:
            self.result.warn("IM001", f"Soul {soul.name} has immune_system but no heal block. Heal runs before immune recovery.", loc)

        if im.share_with_clones and (soul.mitosis is None):
            self.result.warn("IM002", f"Soul {soul.name} has share_with_clones=true but no mitosis block. No clones to share with.", loc)

        import re
        m = re.match(r"(\d+)(ms|s|m|h|d)", im.antibody_lifespan)
        if m:
            val = int(m.group(1))
            unit = m.group(2)
            seconds = {"ms": val / 1000, "s": val, "m": val * 60, "h": val * 3600, "d": val * 86400}.get(unit, val)
            if seconds < 10:
                self.result.error("IM003", f"Antibody lifespan {im.antibody_lifespan} is too short (min 10s).", loc)

    def _check_consciousness(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > consciousness"
        c = soul.consciousness
        if not c.goals:
            self.result.error("CS001", "Consciousness goals list is empty.", loc)
        if c.reflect_every < 1:
            self.result.error("CS002", f"reflect_every must be >= 1, got {c.reflect_every}", loc)
        if not (0.0 < c.goal_threshold <= 1.0):
            self.result.error("CS003", f"goal_threshold must be in (0, 1], got {c.goal_threshold}", loc)
        if c.introspection_depth < 1 or c.introspection_depth > 10:
            self.result.warn("CS004", f"introspection_depth {c.introspection_depth} outside recommended [1, 10]", loc)
        if soul.mind is None:
            self.result.error("CS005", "Consciousness requires a mind for self-reflection.", loc)
        if soul.memory is None:
            self.result.warn("CS006", "Consciousness without memory — no state to reflect on.", loc)

    def _check_metabolism(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > metabolism"
        m = soul.metabolism
        if m.max_energy < 10:
            self.result.error("MB001", f"max_energy must be >= 10, got {m.max_energy}", loc)
        if m.energy_per_cycle <= 0:
            self.result.error("MB002", f"energy_per_cycle must be > 0, got {m.energy_per_cycle}", loc)
        if m.energy_per_cycle > m.max_energy:
            self.result.error("MB003", f"energy_per_cycle ({m.energy_per_cycle}) > max_energy ({m.max_energy})", loc)
        if m.recovery_rate <= 0:
            self.result.error("MB004", f"recovery_rate must be > 0, got {m.recovery_rate}", loc)
        if m.hibernate_threshold < 0 or m.hibernate_threshold >= m.max_energy:
            self.result.error("MB005", f"hibernate_threshold must be in [0, max_energy), got {m.hibernate_threshold}", loc)
        if m.fatigue_tier:
            valid_tiers = {"Tier0A", "Tier0B", "Tier1", "Tier2", "Tier3", "Groq", "Together", "Fireworks", "Cerebras"}
            if m.fatigue_tier not in valid_tiers:
                self.result.error("MB006", f"Invalid fatigue_tier: {m.fatigue_tier}", loc)
        if soul.mind is None:
            self.result.warn("MB007", f"Soul {soul.name} has metabolism but no mind.", loc)

    def _check_symbiosis(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > symbiosis"
        sym = soul.symbiosis
        soul_names = {s.name for s in self.program.souls}
        if not sym.bond_with:
            self.result.error("SY001", "Symbiosis bond_with is empty.", loc)
        for bond_name in sym.bond_with:
            if bond_name not in soul_names:
                self.result.error("SY002", f"Bond target '{bond_name}' does not exist.", loc)
            if bond_name == soul.name:
                self.result.error("SY003", "Soul cannot bond with itself.", loc)
        if sym.shared_memory:
            if soul.memory is None:
                self.result.error("SY004", "Shared memory fields declared but soul has no memory block.", loc)
            else:
                mem_fields = {f.name for f in soul.memory.fields}
                for field_name in sym.shared_memory:
                    if field_name not in mem_fields:
                        self.result.error("SY005", f"Shared field '{field_name}' not in soul memory.", loc)
        if sym.evolve_together and soul.dna is None:
            self.result.warn("SY007", "evolve_together=true but soul has no dna block.", loc)

    def _check_mitosis(self, soul: SoulNode) -> None:
        loc = f"soul {soul.name} > mitosis"
        m = soul.mitosis

        if m.max_clones < 1:
            self.result.error("MT001", f"Mitosis max_clones must be >= 1, got {m.max_clones}", loc)

        if m.max_clones > 10:
            self.result.warn("MT002", f"Mitosis max_clones={m.max_clones} is very high. Consider resource impact.", loc)

        if m.trigger is None:
            self.result.error("MT003", "Mitosis trigger condition is required.", loc)

        if soul.mind is None:
            self.result.error("MT004", f"Soul {soul.name} has mitosis but no mind. Clones need a mind.", loc)

        if soul.heal is None:
            self.result.warn("MT005", f"Soul {soul.name} has mitosis but no heal block. Clones inherit heal rules.", loc)

        if m.min_clones < 0:
            self.result.error("RT001", f"Mitosis min_clones must be >= 0, got {m.min_clones}", loc)

        if m.min_clones >= m.max_clones:
            self.result.error("RT002", f"Mitosis min_clones ({m.min_clones}) must be < max_clones ({m.max_clones})", loc)

        if m.retire_trigger is not None and m.trigger is None:
            self.result.warn("RT003", f"Soul {soul.name} has retire_trigger but no spawn trigger. Clones never spawn.", loc)

        if m.trigger is not None and m.retire_trigger is None:
            self.result.warn("RT004", f"Soul {soul.name} has mitosis but no retire_trigger. Clones never die — potential resource leak.", loc)

        if m.clone_tier:
            valid_tiers = {"Tier0A", "Tier0B", "Tier1", "Tier2", "Tier3", "Groq", "Together", "Fireworks", "Cerebras"}
            if m.clone_tier not in valid_tiers:
                self.result.error("MT006", f"Invalid clone_tier: {m.clone_tier}", loc)

    def _check_nervous_system(self) -> None:
        ns = self.program.nervous_system
        if ns is None:
            if len(self.program.souls) > 1:
                self.result.warn("N001", "Multiple souls defined but no nervous_system. Souls will run independently.")
            return

        for route in ns.routes:
            if isinstance(route, RouteNode):
                self._check_soul_ref(route.source, "nervous_system")
                self._check_soul_ref(route.target, "nervous_system")

            elif isinstance(route, MatchRouteNode):
                self._check_soul_ref(route.source, "nervous_system")
                for arm in route.arms:
                    if arm.target and not arm.is_silence:
                        self._check_soul_ref(arm.target, "nervous_system")

            elif isinstance(route, FanInNode):
                for src in route.sources:
                    self._check_soul_ref(src, "nervous_system")
                self._check_soul_ref(route.target, "nervous_system")

            elif isinstance(route, FanOutNode):
                self._check_soul_ref(route.source, "nervous_system")
                for tgt in route.targets:
                    self._check_soul_ref(tgt, "nervous_system")

            elif isinstance(route, FeedbackNode):
                self._check_soul_ref(route.source_soul, "nervous_system")
                self._check_soul_ref(route.target_soul, "nervous_system")

    def _check_soul_ref(self, name: str, context: str) -> None:
        if name not in self.soul_names:
            self.result.error("N002", f"Reference to undefined soul: {name}", context)

    def _check_evolution(self) -> None:
        evo = self.program.evolution
        if evo is None:
            return

        for mut in evo.mutations:
            parts = mut.target.split(".")
            if len(parts) >= 1:
                soul_name = parts[0]
                if soul_name not in self.soul_names:
                    self.result.error("E001", f"Evolution mutate target references undefined soul: {soul_name}", "evolution")

                soul = next((s for s in self.program.souls if s.name == soul_name), None)
                if soul and len(parts) >= 2 and parts[1] == "dna" and soul.dna is None:
                    self.result.error("E002", f"Evolution targets {soul_name}.dna but soul has no dna block.", "evolution")

    def _check_perception(self) -> None:
        perc = self.program.perception
        if perc is None:
            return

        for rule in perc.rules:
            action = rule.action
            if action.kind == "wake" and action.target:
                if action.target not in self.soul_names:
                    self.result.error("P001", f"Perception wake target references undefined soul: {action.target}", "perception")
            elif action.kind == "broadcast" and action.target:
                if action.target not in self.message_names and action.target not in self.soul_names:
                    self.result.warn("P002", f"Perception broadcast target {action.target} is not a known message or soul.", "perception")

    def _check_speak_listen_types(self) -> None:
        for soul in self.program.souls:
            if soul.instinct is None:
                continue
            self._walk_statements(soul.instinct.statements, soul.name)

    def _walk_statements(self, stmts: list[Any], soul_name: str) -> None:
        for stmt in stmts:
            if isinstance(stmt, SpeakNode):
                if stmt.message_type not in self.message_names:
                    self.result.error(
                        "T001",
                        f"speak uses undefined message type: {stmt.message_type}",
                        f"soul {soul_name} > instinct",
                    )

            elif isinstance(stmt, LetNode):
                if isinstance(stmt.value, dict):
                    if stmt.value.get("kind") == "listen":
                        msg_type = stmt.value.get("type", "")
                        if msg_type not in self.message_names:
                            self.result.error(
                                "T002",
                                f"listen expects undefined message type: {msg_type}",
                                f"soul {soul_name} > instinct",
                            )

            elif isinstance(stmt, IfNode):
                self._walk_statements(stmt.then_body, soul_name)
                self._walk_statements(stmt.else_body, soul_name)

            elif isinstance(stmt, ForNode):
                self._walk_statements(stmt.body, soul_name)

    def _check_nervous_system_cycles(self) -> None:
        ns = self.program.nervous_system
        if ns is None:
            return

        graph: dict[str, list[str]] = {name: [] for name in self.soul_names}
        feedback_edges: set[tuple[str, str]] = set()

        # __session68_nerve_dispatch_helper_v1__
        from ast_nodes import iter_route_edges
        for src, tgt, kind in iter_route_edges(ns):
            if kind == "feedback":
                feedback_edges.add((src, tgt))
            elif src in graph:
                graph[src].append(tgt)

        visited: set[str] = set()
        rec_stack: set[str] = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            for neighbor in graph.get(node, []):
                if (node, neighbor) in feedback_edges:
                    continue
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            rec_stack.discard(node)
            return False

        for node in list(graph.keys()):
            if node not in visited:
                if has_cycle(node):
                    self.result.error(
                        "N003",
                        "Cycle detected in nervous_system without explicit feedback annotation.",
                        "nervous_system",
                    )
                    break

    def _check_noesis(self) -> None:
        has_noesis = hasattr(self.program, 'noesis') and self.program.noesis is not None
        has_resonate = False
        for soul in self.program.souls:
            if not hasattr(soul, 'instinct') or not soul.instinct:
                continue
            stmts = getattr(soul.instinct, 'statements', [])
            for stmt in stmts:
                val = getattr(stmt, 'value', None)
                if isinstance(val, dict) and val.get('kind') == 'resonate':
                    has_resonate = True
                    break
        if has_resonate and not has_noesis:
            self.result.warn(
                "NS001",
                "resonate keyword used without noesis block — will use default config",
            )
        if has_noesis and self.program.noesis.lattice_path:
            from pathlib import Path
            lp = Path(self.program.noesis.lattice_path)
            if not lp.exists() and not lp.is_absolute():
                pass




    def _check_replay(self) -> None:
        if not self.program.world or not getattr(self.program.world, "replay", None):
            return
        r = self.program.world.replay
        loc = getattr(r, "loc", None)
        if r.mode not in ("off", "record", "replay"):
            self.result.error(
                "R001",
                f"Invalid replay.mode '{r.mode}'. Must be one of: off, record, replay.",
                loc,
            )
        if r.enabled and r.mode != "off" and not r.path:
            self.result.error(
                "R002",
                "replay.enabled=true requires replay.path to be set.",
                loc,
            )
        if r.store_type not in ("jsonl", "sqlite"):
            self.result.error(
                "R003",
                f"Invalid replay.store '{r.store_type}'. Must be one of: jsonl, sqlite.",
                loc,
            )
        if r.fsync not in ("every_event", "every_second", "off"):
            self.result.error(
                "R004",
                f"Invalid replay.fsync '{r.fsync}'. Must be one of: every_event, every_second, off.",
                loc,
            )

    def _check_custom_senses(self) -> None:
        builtin = {"http_get", "http_post", "superbrain_search", "shell_exec"}
        seen: dict[str, object] = {}
        for sense in getattr(self.program, "custom_senses", []):
            loc = getattr(sense, "loc", None)
            if sense.name in builtin:
                self.result.error(
                    "S020",
                    f"Custom sense '{sense.name}' shadows builtin sense. Rename it.",
                    loc,
                )
                continue
            if sense.name in seen:
                self.result.error(
                    "S023",
                    f"Duplicate custom sense declaration: '{sense.name}'.",
                    loc,
                )
                continue
            seen[sense.name] = sense
            transports = [t for t in (sense.http_get, sense.http_post, sense.shell) if t]
            if not transports:
                self.result.error(
                    "S021",
                    f"Custom sense '{sense.name}' has no transport. Declare http_get, http_post, or shell.",
                    loc,
                )
            elif len(transports) > 1:
                self.result.error(
                    "S022",
                    f"Custom sense '{sense.name}' has multiple transports. Pick one: http_get, http_post, or shell.",
                    loc,
                )

    # __policy_validator_v1__
    def _check_policies(self) -> None:
        if not self.program.world or not self.program.world.policies:
            return
        seen_names: set[str] = set()
        for policy in self.program.world.policies:
            loc: str = f"world > policy {policy.name}"

            if policy.name in seen_names:
                self.result.error(
                    "PL001",
                    f"Duplicate policy name: {policy.name}",
                    loc,
                )
            seen_names.add(policy.name)

            if policy.signal is None:
                self.result.error(
                    "PL002",
                    f"Policy {policy.name} has no signal expression. Every policy MUST define a signal.",
                    loc,
                )

            if not (0.0 < policy.weight <= 10.0):
                self.result.error(
                    "PL003",
                    f"Policy {policy.name} weight must be in (0.0, 10.0], got {policy.weight}",
                    loc,
                )

            if policy.window < 0:
                self.result.error(
                    "PL004",
                    f"Policy {policy.name} window must be >= 0, got {policy.window}",
                    loc,
                )

            # __inject_message_validator_v1__
            if policy.action == "inject_message":
                if not policy.message:
                    self.result.error(
                        "PL006",
                        f"Policy {policy.name} uses action: inject_message but has no 'message' clause.",
                        loc,
                    )
                if policy.inject_as is not None and policy.inject_as not in ("system", "user"):
                    self.result.error(
                        "PL007",
                        f"Policy {policy.name} inject_as must be 'system' or 'user', got '{policy.inject_as}'.",
                        loc,
                    )

            if policy.kind is not None and policy.kind.strip() == "":
                self.result.error(
                    "PL005",
                    f"Policy {policy.name} kind, if provided, must be a non-empty string.",
                    loc,
                )

            # PL008 to PL011, warnings: a policy no gate runs is still the
            # input of the coverage proof.
            # __s522_policy_enforcement_warnings_v1__
            from intervention import policy_enforcement, policy_limits
            for code, why in (policy_enforcement(policy, self.program.world)
                              or policy_limits(policy, self.program)):
                self.result.warn(
                    code,
                    f"Policy {policy.name} declares {policy.action}: {why}.",
                    loc,
                )

    def _check_sequence_law_events(self) -> None:  # __phase2_stage2_events_validator_v1__
        world = self.program.world
        if world is None:
            return
        loc = f"world {world.name}"
        declared = list(world.events)
        seen: set[str] = set()
        duplicates: list[str] = []
        for name in declared:
            if name in seen and name not in duplicates:
                duplicates.append(name)
            seen.add(name)
        for dup in duplicates:
            self.result.error(
                "SE003",
                f"Duplicate event label '{dup}' in world.events.",
                loc,
            )
        if not world.sequence_laws:
            return
        if not declared:
            self.result.error(
                "SE001",
                "world has sequence laws but no 'events { ... }' block; declare every event label used by 'law before(...)' etc.",
                loc,
            )
            return
        for law in world.sequence_laws:
            if law.kind == "at_most":  # __phase2_stage8_at_most_validator_v1__
                labels = (law.before_label,)
            else:
                labels = (law.before_label, law.after_label)
            for label in labels:
                if label not in seen:
                    self.result.error(
                        "SE002",
                        f"Sequence law references undeclared event label '{label}'. Add it to world.events {{ ... }} or remove the law.",
                        loc,
                    )


    def _check_gated_action_events(self) -> None:  # __s141_u3_gated_validator_v1__
        world = self.program.world
        if world is None:
            return
        if not world.gated_actions:
            return
        loc = f"world {world.name}"
        declared = set(world.events)
        if not declared:
            self.result.error(
                "GA001",
                "world has gated actions but no 'events { ... }' "
                "block; declare every action label used by "
                "'law gated(...)'.",
                loc,
            )
            return
        for law in world.gated_actions:
            if law.action not in declared:
                self.result.error(
                    "GA002",
                    f"Gated action references undeclared event label "
                    f"'{law.action}'. Add it to world.events {{ ... }} "
                    f"or remove the 'law gated(...)' declaration.",
                    loc,
                )

    def _check_gated_quorum(self) -> None:  # __s153_u2_1_gated_quorum_validator_v1__
        world = self.program.world
        if world is None:
            return
        loc = f"world {world.name}"
        for law in world.gated_actions:
            if law.quorum < 1:
                self.result.error(
                    "GA003",
                    f"Gated action '{law.action}' declares quorum "
                    f"{law.quorum}; quorum must be at least 1. A gated "
                    f"action requires at least one approver.",
                    loc,
                )



def validate_program(program: NousProgram) -> ValidationResult:
    """Validate a NousProgram. Returns ValidationResult."""
    validator = NousValidator(program)
    return validator.validate()
