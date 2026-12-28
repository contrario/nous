"""
NOUS Living AST v2.0 — Ψυχόδενδρο (Psychodendro)
===================================================
Pydantic V2 nodes for the runtime-mutable AST.
Every node is typed, validated, serializable.
"""
from __future__ import annotations

import re
from enum import Enum
from typing import Any, Iterator, Optional, Union, Literal
from pydantic import BaseModel, Field
# __cost_cap_imports_v1__
from decimal import Decimal


class Tier(str, Enum):
    TIER0A = "Tier0A"
    TIER0B = "Tier0B"
    TIER1 = "Tier1"
    TIER2 = "Tier2"
    TIER3 = "Tier3"
    GROQ = "Groq"
    TOGETHER = "Together"
    FIREWORKS = "Fireworks"
    CEREBRAS = "Cerebras"


class HealStrategy(str, Enum):
    RETRY = "retry"
    LOWER = "lower"
    RAISE = "raise"
    HIBERNATE = "hibernate"
    FALLBACK = "fallback"
    DELEGATE = "delegate"
    ALERT = "alert"
    SLEEP = "sleep"


class NousNode(BaseModel):
    model_config = {"extra": "forbid"}


# ═══════════════════════════════════════════
# LAW
# ═══════════════════════════════════════════

class LawCost(NousNode):
    kind: str = "cost"
    amount: float
    currency: str = "USD"
    per: str = "cycle"


# __cost_cap_class_v1__
class CostCap(NousNode):
    """Total cost ceiling for a world's execution.

    Distinct from LawCost (per-cycle recurring) and LawCurrency
    (currency-typed law value). Enforced at compile-time via SMT
    verification when --smt is enabled. Session 62 Phase 2.
    """
    amount: Decimal
    currency: Literal["USD", "EUR"] = "USD"


# __cost_cap_tokens_class_v1__
class TokensDecl(NousNode):
    """Per-soul token estimate for SMT cost verification.

    Required under --smt for every soul whose enclosing world
    declares a cost_cap. Without --smt, this declaration is
    ignored at compile time. Session 62 Phase 3a.

    `input`/`output` are upper-bound integer token counts.
    Phase 5 may extend these to interval ranges [min,max].
    """
    input: int
    output: int


class LawCurrency(NousNode):
    kind: str = "currency"
    amount: float
    currency: str = "USD"


class LawDuration(NousNode):
    kind: str = "duration"
    value: int
    unit: str


class LawConstitutional(NousNode):
    kind: str = "constitutional"
    count: int


class LawBool(NousNode):
    kind: str = "bool"
    value: bool


class LawInt(NousNode):
    kind: str = "int"
    value: int


LawExpr = Union[LawCost, LawCurrency, LawDuration, LawConstitutional, LawBool, LawInt]


class LawNode(NousNode):
    name: str
    expr: LawExpr


class LawSequenceNode(NousNode):  # __phase2_stage1_skeleton_ast_v1__
    """Phase 2 sequence obligation: 'law before(A, B)' etc.

    Carries no expr -- the constraint shape is encoded in `kind` + the
    two event labels. Kept SEPARATE from LawNode (which is named +
    expression-shaped) to keep the existing API untouched.

    Stage 1 ships only `kind='before'`. Stage 2+ add 'never_after',
    'after_only', and counter-shaped constraints.
    """
    kind: str  # 'before'
    before_label: str
    after_label: Optional[str] = None  # __phase2_stage8_at_most_ast_v1__
    count: Optional[int] = None  # __phase2_stage8_at_most_ast_v1__


class LawGatedNode(NousNode):  # __s141_u2_gated_ast_v1__
    """S141 authorization-completeness: 'law gated(<action>)'.

    Declares <action> as requiring an approver attestation at
    conformance time. One field (the action label); kept SEPARATE
    from LawSequenceNode (ordering) and LawNode (named+expression) so
    the sequence and classic machinery stay untouched.
    """
    action: str
    quorum: int = 1  # __s153_u2_1_gated_quorum_ast_v1__


# ═══════════════════════════════════════════
# WORLD
# ═══════════════════════════════════════════

class TelemetryNode(NousNode):
    enabled: bool = True
    exporter: str = "console"
    endpoint: Optional[str] = None
    sample_rate: float = 1.0
    trace_senses: bool = True
    trace_llm: bool = True
    buffer_size: int = 1000



# ═══════════════════════════════════════════
# REPLAY — deterministic event sourcing
# ═══════════════════════════════════════════
class ReplayConfigNode(NousNode):
    enabled: bool = False
    mode: str = "off"
    store_type: str = "jsonl"
    path: Optional[str] = None
    fsync: str = "every_event"
    seed_base: int = 0
    capture: list[str] = Field(default_factory=lambda: ["sense", "memory", "clock", "random"])

class WorldNode(NousNode):
    name: str
    laws: list[LawNode] = Field(default_factory=list)
    sequence_laws: list[LawSequenceNode] = Field(
        default_factory=list
    )  # __phase2_stage1_skeleton_ast_v1__
    gated_actions: list[LawGatedNode] = Field(
        default_factory=list
    )  # __s141_u2_gated_ast_v1__
    events: list[str] = Field(default_factory=list)  # __phase2_stage2_events_ast_field_v1__
    policies: list["PolicyNode"] = Field(default_factory=list)
    cost_cap: Optional["CostCap"] = None  # __cost_cap_field_v1__
    max_ticks: Optional[int] = None  # __cost_cap_max_ticks_field_v1__
    heartbeat: Optional[str] = None
    timezone: Optional[str] = None
    telemetry: Optional[TelemetryNode] = None
    replay: Optional[ReplayConfigNode] = None
    config: dict[str, Any] = Field(default_factory=dict)


# ═══════════════════════════════════════════
# MESSAGE
# ═══════════════════════════════════════════

class MessageFieldNode(NousNode):
    name: str
    type_expr: str
    default: Optional[Any] = None


class MessageNode(NousNode):
    name: str
    fields: list[MessageFieldNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# TYPES
# ═══════════════════════════════════════════

class TypeExpr(NousNode):
    base: str
    is_list: bool = False
    is_optional: bool = False
    key_type: Optional[str] = None
    value_type: Optional[str] = None


# ═══════════════════════════════════════════
# MEMORY
# ═══════════════════════════════════════════

class FieldDeclNode(NousNode):
    name: str
    type_expr: str
    default: Any = None


class MemoryNode(NousNode):
    fields: list[FieldDeclNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# EXPRESSIONS
# ═══════════════════════════════════════════

class ExprNode(NousNode):
    kind: str
    value: Any = None
    left: Optional[ExprNode] = None
    right: Optional[ExprNode] = None
    op: Optional[str] = None
    args: list[Any] = Field(default_factory=list)
    children: list[ExprNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# STATEMENTS
# ═══════════════════════════════════════════

class LetNode(NousNode):
    name: str
    value: Any


class RememberNode(NousNode):
    name: str
    op: str = "="
    value: Any


class SpeakNode(NousNode):
    message_type: str
    args: dict[str, Any] = Field(default_factory=dict)
    target_world: Optional[str] = None


class ListenNode(NousNode):
    target_soul: str
    message_type: str
    bind_name: str


class GuardNode(NousNode):
    condition: Any
    else_action: Optional[Any] = None  # __session85_guard_else_ast_v1__


class SenseCallNode(NousNode):
    tool_name: str
    args: dict[str, Any] = Field(default_factory=dict)
    bind_name: Optional[str] = None


def duration_ms(value: str) -> int:
    match = re.fullmatch(r"(\d+)(ms|s|m|h|d)", value)
    if not match:
        raise ValueError(f"Invalid duration {value!r}")
    factors = {"ms": 1, "s": 1000, "m": 60000, "h": 3600000, "d": 86400000}
    return int(match[1]) * factors[match[2]]


def duration_seconds(value: str, *, heartbeat: bool = False) -> int | float:
    ms = heartbeat_ms(value) if heartbeat else duration_ms(value)
    return ms / 1000 if ms % 1000 else ms // 1000


def heartbeat_ms(value: str) -> int:
    ms = duration_ms(value)
    if not ms:
        raise ValueError("heartbeat must be positive")
    return ms


class SleepNode(NousNode):
    duration: str = Field(pattern=r"^\d+(ms|s|m|h|d)$")


class IfNode(NousNode):
    condition: Any
    then_body: list[Any] = Field(default_factory=list)
    else_body: list[Any] = Field(default_factory=list)


class ForNode(NousNode):
    var_name: str
    iterable: Any
    body: list[Any] = Field(default_factory=list)


StatementNode = Union[
    LetNode, RememberNode, SpeakNode, ListenNode,
    GuardNode, SenseCallNode, SleepNode, IfNode, ForNode
]


# ═══════════════════════════════════════════
# INSTINCT
# ═══════════════════════════════════════════

class InstinctNode(NousNode):
    statements: list[Any] = Field(default_factory=list)


# ═══════════════════════════════════════════
# DNA
# ═══════════════════════════════════════════

class GeneNode(NousNode):
    name: str
    value: Any
    range: list[Any] = Field(default_factory=list)


class DnaNode(NousNode):
    genes: list[GeneNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# HEAL
# ═══════════════════════════════════════════

class HealActionNode(NousNode):
    strategy: HealStrategy
    params: dict[str, Any] = Field(default_factory=dict)


class HealRuleNode(NousNode):
    error_type: str
    actions: list[HealActionNode] = Field(default_factory=list)


class HealNode(NousNode):
    rules: list[HealRuleNode] = Field(default_factory=list)


# __s109_u1_heal_path_digest_v1__
import hashlib as _s109_hashlib
import json as _s109_json
from decimal import Decimal as _S109Decimal


class HealPathProjectionError(RuntimeError):
    """Raised when a heal-rule projection cannot be canonicalized safely."""


def _s109_canonical_number(value: object) -> str:
    if isinstance(value, bool):
        raise HealPathProjectionError(
            "bool is not a canonicalizable numeric leaf in a heal projection"
        )
    if isinstance(value, (int, float)):
        return str(_S109Decimal(str(value)))
    raise HealPathProjectionError(
        "non-numeric value passed to numeric canonicalizer"
    )


def _s109_normalize_projection(node: object, under_params: bool) -> object:
    if isinstance(node, bool):
        if under_params:
            raise HealPathProjectionError(
                "bool leaf under params is not canonicalizable"
            )
        return node
    if isinstance(node, (int, float)):
        if not under_params:
            raise HealPathProjectionError(
                "numeric leaf outside params in heal projection: " + repr(node)
            )
        return _s109_canonical_number(node)
    if isinstance(node, dict):
        out: dict[str, object] = {}
        for key, val in node.items():
            if not isinstance(key, str):
                raise HealPathProjectionError(
                    "non-string key in heal projection: " + repr(key)
                )
            child_under = under_params or (key == "params")
            out[key] = _s109_normalize_projection(val, child_under)
        return out
    if isinstance(node, list):
        return [_s109_normalize_projection(item, under_params) for item in node]
    if isinstance(node, str) or node is None:
        return node
    raise HealPathProjectionError(
        "unsupported leaf type in heal projection: " + type(node).__name__
    )


def heal_path_preimage_bytes(rule: HealRuleNode) -> bytes:
    if not isinstance(rule, HealRuleNode):
        raise HealPathProjectionError(
            "heal_path_preimage_bytes requires a HealRuleNode"
        )
    projection = _s109_normalize_projection(
        rule.model_dump(mode="json"), under_params=False
    )
    return _s109_json.dumps(
        projection, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def heal_path_digest(rule: HealRuleNode) -> str:
    return _s109_hashlib.sha256(heal_path_preimage_bytes(rule)).hexdigest()


# ═══════════════════════════════════════════
# MIND
# ═══════════════════════════════════════════

class MindNode(NousNode):
    model: str
    tier: Tier





# ═══════════════════════════════════════════
# DREAM SYSTEM — Speculative Pre-computation
# ═══════════════════════════════════════════

class DreamMindNode(NousNode):
    model: str
    tier: Tier


class DreamSystemNode(NousNode):
    enabled: bool = True
    trigger_idle_sec: int = 30
    dream_mind: Optional[DreamMindNode] = None
    max_cache: int = 20
    speculation_depth: int = 3


# ═══════════════════════════════════════════
# IMMUNE SYSTEM — Adaptive Recovery
# ═══════════════════════════════════════════

class ImmuneSystemNode(NousNode):
    adaptive_recovery: bool = True
    share_with_clones: bool = True
    antibody_lifespan: str = "3600s"


# ═══════════════════════════════════════════
# MITOSIS — Self-Replication
# ═══════════════════════════════════════════

class ConsciousnessNode(NousNode):
    goals: list[str] = Field(default_factory=list)
    reflect_every: int = 10
    self_model: bool = True
    goal_threshold: float = 0.7
    introspection_depth: int = 3


class MetabolismNode(NousNode):
    max_energy: int = 100
    energy_per_cycle: float = 5.0
    recovery_rate: float = 2.0
    fatigue_tier: Optional[str] = None
    hibernate_threshold: int = 10
    recovery_idle_sec: int = 30


class SymbiosisNode(NousNode):
    bond_with: list[str] = Field(default_factory=list)
    shared_memory: list[str] = Field(default_factory=list)
    sync_interval: str = "10s"
    evolve_together: bool = False


class MitosisNode(NousNode):
    trigger: Any = None
    max_clones: int = 3
    cooldown: str = "60s"
    clone_tier: Optional[str] = None
    verify: bool = True
    retire_trigger: Any = None
    retire_cooldown: str = "120s"
    min_clones: int = 0



# ═══════════════════════════════════════════
# CUSTOM SENSE — user-defined tool (Senses v2)
# ═══════════════════════════════════════════
class CustomSenseNode(NousNode):
    name: str
    description: Optional[str] = None
    http_get: Optional[str] = None
    http_post: Optional[str] = None
    shell: Optional[str] = None
    method: Optional[str] = None
    timeout: int = 10
    headers: dict[str, Any] = Field(default_factory=dict)
    body_template: Optional[str] = None
    returns: str = "string"
    cache_ttl: int = 0


# ═══════════════════════════════════════════
# EMOTIONS — mood state subsystem
# ═══════════════════════════════════════════
class EmotionsNode(NousNode):
    enabled: bool = True
    valence: float = 0.5
    arousal: float = 0.3
    confidence: float = 0.7
    fatigue: float = 0.0
    decay_rate: float = 0.05
    fatigue_per_cycle: float = 0.02

# ═══════════════════════════════════════════
# SOUL
# ═══════════════════════════════════════════

class SoulNode(NousNode):
    name: str
    mind: Optional[MindNode] = None
    tokens: Optional["TokensDecl"] = None  # __cost_cap_tokens_field_v1__
    senses: list[str] = Field(default_factory=list)
    memory: Optional[MemoryNode] = None
    instinct: Optional[InstinctNode] = None
    dna: Optional[DnaNode] = None
    heal: Optional[HealNode] = None
    mitosis: Optional[MitosisNode] = None
    immune_system: Optional[ImmuneSystemNode] = None
    dream_system: Optional[DreamSystemNode] = None
    symbiosis: Optional[SymbiosisNode] = None
    metabolism: Optional[MetabolismNode] = None
    consciousness: Optional[ConsciousnessNode] = None
    emotions: Optional[EmotionsNode] = None


# ═══════════════════════════════════════════
# NERVOUS SYSTEM
# ═══════════════════════════════════════════

class RouteNode(NousNode):
    source: str
    target: str


class MatchArmNode(NousNode):
    condition: Any
    target: Optional[str] = None
    is_silence: bool = False


class MatchRouteNode(NousNode):
    source: str
    arms: list[MatchArmNode] = Field(default_factory=list)


class FanInNode(NousNode):
    sources: list[str]
    target: str


class FanOutNode(NousNode):
    source: str
    targets: list[str]


class FeedbackNode(NousNode):
    source_soul: str
    source_field: str
    target_soul: str
    target_field: str


NerveStatement = Union[RouteNode, MatchRouteNode, FanInNode, FanOutNode, FeedbackNode]


# __NERVE_DISPATCH_HELPER_v1__
def iter_route_edges(
    nervous_system: Optional["NervousSystemNode"],
) -> Iterator[tuple[str, str, str]]:
    """Yield (source, target, kind) for every NerveStatement edge.

    Canonical dispatcher over RouteNode, MatchRouteNode, FanInNode,
    FanOutNode, FeedbackNode. Consumers MUST NOT reimplement this with
    isinstance ladders elsewhere; extend this function instead.

    kind is one of: "route", "match", "fanin", "fanout", "feedback".
    Silence arms (arm.is_silence == True or arm.target is None) are skipped.
    """
    if nervous_system is None or not nervous_system.routes:
        return
    for stmt in nervous_system.routes:
        if isinstance(stmt, RouteNode):
            yield (stmt.source, stmt.target, "route")
        elif isinstance(stmt, MatchRouteNode):
            for arm in stmt.arms:
                if arm.target and not arm.is_silence:
                    yield (stmt.source, arm.target, "match")
        elif isinstance(stmt, FanInNode):
            for src in stmt.sources:
                yield (src, stmt.target, "fanin")
        elif isinstance(stmt, FanOutNode):
            for tgt in stmt.targets:
                yield (stmt.source, tgt, "fanout")
        elif isinstance(stmt, FeedbackNode):
            yield (stmt.source_soul, stmt.target_soul, "feedback")
        else:
            raise TypeError(
                f"unknown NerveStatement subtype: {type(stmt).__name__}"
            )


class NervousSystemNode(NousNode):
    routes: list[NerveStatement] = Field(default_factory=list)


# ═══════════════════════════════════════════
# EVOLUTION
# ═══════════════════════════════════════════

class MutateStrategyNode(NousNode):
    name: str
    params: dict[str, Any] = Field(default_factory=dict)


class MutateBlockNode(NousNode):
    target: str
    strategy: Optional[MutateStrategyNode] = None
    survive_condition: Any = None
    rollback_condition: Any = None


class EvolutionNode(NousNode):
    schedule: Optional[str] = None
    fitness: Any = None
    mutations: list[MutateBlockNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# PERCEPTION
# ═══════════════════════════════════════════

class PerceptionTriggerNode(NousNode):
    kind: str
    name: str
    args: list[Any] = Field(default_factory=list)


class PerceptionActionNode(NousNode):
    kind: str
    target: Optional[str] = None


class PerceptionRuleNode(NousNode):
    trigger: PerceptionTriggerNode
    action: PerceptionActionNode


class PerceptionNode(NousNode):
    rules: list[PerceptionRuleNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# NOESIS — Symbolic Intelligence
# ═══════════════════════════════════════════

class NoesisConfigNode(NousNode):
    lattice_path: Optional[str] = None
    oracle_threshold: float = 0.3
    auto_learn: bool = True
    auto_evolve: bool = False
    gap_tracking: bool = True


class ResonateNode(NousNode):
    query: Any = None
    bind_name: Optional[str] = None
    guard_field: Optional[str] = None
    guard_threshold: Optional[float] = None


# ═══════════════════════════════════════════
# IMPORT
# ═══════════════════════════════════════════

class ImportNode(NousNode):
    path: Optional[str] = None
    package: Optional[str] = None


# ═══════════════════════════════════════════
# TEST
# ═══════════════════════════════════════════

class TestAssertNode(NousNode):
    condition: Any


class TestSetupNode(NousNode):
    statements: list[Any] = Field(default_factory=list)


class TestNode(NousNode):
    name: str
    asserts: list[TestAssertNode] = Field(default_factory=list)
    setups: list[TestSetupNode] = Field(default_factory=list)




# ═══════════════════════════════════════════
# TOPOLOGY — Distributed Deployment
# ═══════════════════════════════════════════

class ServerNode(NousNode):
    name: str
    host: str
    port: int = 9100
    souls: list[str] = Field(default_factory=list)
    config: dict[str, Any] = Field(default_factory=dict)


class TopologyNode(NousNode):
    servers: list[ServerNode] = Field(default_factory=list)

# ═══════════════════════════════════════════
# PROGRAM (ROOT)
# ═══════════════════════════════════════════

class NousProgram(NousNode):
    noesis: Optional[NoesisConfigNode] = None
    world: Optional[WorldNode] = None
    messages: list[MessageNode] = Field(default_factory=list)
    souls: list[SoulNode] = Field(default_factory=list)
    nervous_system: Optional[NervousSystemNode] = None
    evolution: Optional[EvolutionNode] = None
    perception: Optional[PerceptionNode] = None
    topology: Optional[TopologyNode] = None
    imports: list[ImportNode] = Field(default_factory=list)
    tests: list[TestNode] = Field(default_factory=list)
    custom_senses: list[CustomSenseNode] = Field(default_factory=list)


# ═══════════════════════════════════════════
# POLICY (Phase G Layer 2 governance rules)
# ═══════════════════════════════════════════
# __policy_ast_v1__

PolicyAction = Literal[
    "log_only",
    "intervene",
    "block",
    "inject_message",
    "abort_cycle",
]


class PolicyKindClause(NousNode):
    value: str


class PolicySignalClause(NousNode):
    expr: Any


class PolicyWindowClause(NousNode):
    value: int


class PolicyWeightClause(NousNode):
    value: float


class PolicyActionClause(NousNode):
    value: PolicyAction


class PolicyDescriptionClause(NousNode):
    value: str


class PolicyNode(NousNode):
    name: str
    kind: Optional[str] = None
    signal: Any = None
    window: int = 0
    weight: float = 1.0
    action: PolicyAction = "log_only"
    description: str = ""
    # __inject_message_grammar_v1__
    inject_as: Optional[str] = None
    message: Optional[str] = None
