"""
intervention.py - NOUS Phase G Layer 3: Intervention primitive

# __intervention_engine_v1__

Runtime governance enforcement. Given a RiskEngine populated with
_POLICIES (Layer 2) or YAML rules (Layer 1), intercept every event
before it is appended to the EventStore and dispatch the policy
action (log_only / intervene / block / abort_cycle / inject_message).

Design:
  - Synchronous. Hot path must be cheap.
  - No-op when no rules loaded.
  - Raises explicit exceptions that the ReplayContext handles.
  - Emits a governance.intervention audit event on every triggering.

Actions (v4.7.0):
  log_only        -> audit event, pass
  intervene       -> audit event, pass (generic hook for dashboard/Layer 4)
  block           -> audit event, raise InterventionBlocked
  abort_cycle     -> audit event, raise InterventionAborted
  inject_message  -> audit event + warning, pass (stub for Layer 4)

A policy is asked whether or not the run is recorded; only the audit event
needs a record, and without one a log line stands in its place. After a
block or an abort_cycle the action does not run and the cycle ends; the
soul wakes at its next heartbeat or message.  # __s525_policy_stop_v1__
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any, Optional

from risk_engine import RiskEngine, RiskAssessment
from risk_engine import _SANDBOX_BUILTINS

# Names a signal can read at any gate, beside the gate's own: the engine's
# namespace (RiskEngine.assess) and the sandbox's functions.
_SIGNAL_BUILTINS: frozenset[str] = frozenset(_SANDBOX_BUILTINS)
SIGNAL_BASE_NAMES: frozenset[str] = _SIGNAL_BUILTINS | frozenset({
    "seq_id", "soul", "cycle", "kind", "data",
    "value", "count", "mean", "std", "recent",
})


logger = logging.getLogger(__name__)

_VALID_ACTIONS: frozenset[str] = frozenset({
    "log_only",
    "intervene",
    "block",
    "abort_cycle",
    "inject_message",
})


BLOCKING_ACTIONS: frozenset[str] = frozenset({"block", "abort_cycle"})

# The three gates of replay_runtime.py and the names each hands a signal.
# The validator and nous verify-coverage read this table; a test holds it
# to what the runtime hands over.  # __s522_probe_table_v1__
GATE_PROBES: dict[str, frozenset[str]] = {
    "sense.invoke": frozenset({"sense", "args", "key"}),
    "llm.request": frozenset({
        "provider", "model", "prompt_hash", "messages_preview",
        "temperature", "seed", "key",
    }),
    "memory.write": frozenset({"field", "old", "new"}),
}

# Where each gate stands, for the label of nous verify-coverage. Each asks
# before the action. `nous run` without --hot runs no sense and writes no
# memory; its model calls ask at llm.request with --mode live.
GATE_PLACES: dict[str, str] = {
    "sense.invoke": "before the sense runs",
    "llm.request": "before the model is called",
    "memory.write": "before the field is written",
}


def _config_reads_as_literal(path: str, config: Any) -> bool:
    """Whether codegen puts this world.config value in the signal as a
    literal; any other world reference stops the generation. A test holds
    it to NousCodeGen._world_config_literal.  # __s522_world_config_v1__"""
    prefix, _, key = path.partition(".")
    if prefix != "config" or not key or "." in key or not isinstance(config, dict) or key not in config:
        return False
    value = config[key]
    if isinstance(value, str):
        return len(value) >= 2 and value[0] == value[-1] == '"'
    return type(value) in (int, bool) or (type(value) is float and math.isfinite(value))


def _signal_names(expr: Any, config: Any = None) -> set[str]:
    """Free names of a parsed policy signal."""
    if isinstance(expr, str):
        root = expr.split(".", 1)[0]
        return {root} if root.isidentifier() else set()
    if isinstance(expr, (list, tuple)):
        return set().union(*(_signal_names(x, config) for x in expr))
    if isinstance(expr, dict):
        # names the generated predicate reads without the source naming them
        if expr.get("kind") == "world_ref":
            path = str(expr.get("path", ""))
            return (set() if _config_reads_as_literal(path, config)
                    else {f"world.{path}"})
        if expr.get("kind") == "message_construct":
            return {str(expr.get("type", ""))}
        skip = {"kind", "op", "attr", "method", "path", "type"}
        parts = (expr.values() if "kind" not in expr else
                 (v for k, v in expr.items() if k not in skip))
        return set().union(*(_signal_names(v, config) for v in parts))
    return set()


def policy_enforcement(policy: Any, world: Any) -> list[tuple[str, str]]:
    """Why a declared blocking policy does not stop what it names.

    Returns (code, message) pairs; an empty list means that a gate asks the
    policy before the action. Static: it reads the declaration and runs
    nothing.  # __s522_policy_enforcement_v1__
    """
    if getattr(policy, "action", None) not in BLOCKING_ACTIONS:
        return []
    kind = getattr(policy, "kind", None)
    if kind and kind not in GATE_PROBES:
        return [("PL008", f"no gate has the kind '{kind}'")]
    out: list[tuple[str, str]] = []
    probes = ([GATE_PROBES[kind]] if kind else list(GATE_PROBES.values()))
    known = frozenset.intersection(*probes) | SIGNAL_BASE_NAMES
    names = _signal_names(getattr(policy, "signal", None),
                          getattr(world, "config", None))
    unknown = sorted(names - known)
    if unknown:
        where = f"at {kind}" if kind else "at every gate, and it has no kind"
        out.append((
            "PL009",
            f"the signal reads {', '.join(unknown)}, not there {where}; "
            f"reading it is an error, and an error stops the action. There: "
            f"{', '.join(sorted(known - _SIGNAL_BUILTINS))}",
        ))
    return out


def _speaks(node: Any) -> bool:
    """Whether a statement, or one inside it, sends a message."""
    if isinstance(node, (list, tuple)):
        return any(_speaks(x) for x in node)
    if type(node).__name__ == "SpeakNode":
        return True
    fields = getattr(type(node), "model_fields", None)
    return bool(fields) and any(_speaks(getattr(node, f, None)) for f in fields)


def policy_limits(policy: Any, program: Any) -> list[tuple[str, str]]:
    """What a blocking policy that a gate asks still does not do: leave an
    event (PL010), or stop a message (PL011).  # __s525_policy_limits_v1__"""
    if getattr(policy, "action", None) not in BLOCKING_ACTIONS:
        return []
    out: list[tuple[str, str]] = []
    world = getattr(program, "world", None)
    replay = getattr(world, "replay", None)
    records = (getattr(replay, "enabled", False)
               and getattr(replay, "mode", "off") == "record")
    topology = getattr(program, "topology", None)
    if records and topology is not None and getattr(topology, "servers", None):
        out.append(("PL010", "a world with a topology does not record, though "
                    "its replay block says so: a stop leaves a log line and "
                    "no event"))
    elif not records:
        out.append(("PL010", "the world does not record (replay enabled, mode "
                    "record): a stop leaves a log line and no event"))
    if not getattr(policy, "kind", None) and any(
            _speaks(getattr(soul, "instinct", None))
            for soul in getattr(program, "souls", None) or []):
        out.append(("PL011", "it has no kind, and no gate is asked before "
                    "speak: it does not stop a message"))
    return out


@dataclass(frozen=True)
class InterventionOutcome:
    """Result of running an event through InterventionEngine.check()."""
    triggered: bool
    action: str
    policy_names: tuple[str, ...]
    score: float
    reasons: tuple[str, ...]
    event_kind: str
    event_seq_id: int
    inject_role: str = ""
    inject_content: str = ""
    # "policy: error" of each policy whose signal raised, and of the engine.
    errors: tuple[str, ...] = ()  # __s522_fail_closed_v1__

    def to_audit_data(self) -> dict[str, Any]:
        """Serialise for governance.intervention event payload."""
        data: dict[str, Any] = {
            "action": self.action,
            "policies": list(self.policy_names),
            "score": self.score,
            "reasons": list(self.reasons),
            "triggering_event_kind": self.event_kind,
            "inject_role": self.inject_role,
            "inject_content": self.inject_content,
            "triggering_event_seq_id": self.event_seq_id,
        }
        if self.errors:
            data["errors"] = list(self.errors)
        return data


class InterventionError(Exception):
    """Base class for intervention-driven control flow."""

    def __init__(self, outcome: InterventionOutcome) -> None:
        super().__init__(
            f"intervention: action={outcome.action} "
            f"policies={outcome.policy_names} score={outcome.score:.3f}"
        )
        self.outcome: InterventionOutcome = outcome


class InterventionBlocked(InterventionError):
    """Raised when action=block. Event emission is halted."""
    pass


class InterventionAborted(InterventionError):
    """Raised when action=abort_cycle. Current soul cycle terminates."""
    pass


class InterventionEngine:
    """
    Wraps a RiskEngine + policy action map. Called for every event.

    Usage:
        engine = InterventionEngine(rules=_POLICIES, actions=_POLICY_ACTIONS)
        outcome = engine.check(event)   # may raise InterventionBlocked/Aborted
        # on log_only / intervene / inject_message: outcome.triggered can be True
        # but execution continues. Caller emits audit event via outcome.

    No-op mode: if rules is empty, check() returns a non-triggered outcome
    immediately. Zero overhead beyond one tuple length check.
    """

    def __init__(
        self,
        rules: Optional[list[Any]] = None,
        actions: Optional[dict[str, str]] = None,
        inject_configs: Optional[dict[str, dict]] = None,
    ) -> None:
        self._rules: list[Any] = list(rules) if rules else []
        self._actions: dict[str, str] = dict(actions) if actions else {}
        self._inject_configs: dict[str, dict] = dict(inject_configs) if inject_configs else {}
        self._engine: Optional[RiskEngine] = None
        if self._rules:
            self._engine = RiskEngine(self._rules)

    @property
    def enabled(self) -> bool:
        return self._engine is not None

    def action_for(self, policy_name: str) -> str:
        """Return the action for a triggered policy. Defaults to log_only."""
        a = self._actions.get(policy_name, "log_only")
        if a not in _VALID_ACTIONS:
            logger.warning(
                "intervention: unknown action %r for policy %s, treating as log_only",
                a, policy_name,
            )
            return "log_only"
        return a

    def declaration(self) -> tuple[Any, ...]:
        """What was declared, for a comparison of two engines. A rule holds
        its action; an injected message is kept beside it."""
        return tuple((r, self._inject_configs.get(r.name))
                     for r in self._rules)

    def blocking_policies_at(self, kind: str) -> tuple[str, ...]:
        """Names of the block and abort_cycle policies asked at a gate."""
        return tuple(
            r.name for r in self._rules
            if (not r.kind_filter or kind in r.kind_filter)
            and self.action_for(r.name) in BLOCKING_ACTIONS
        )

    def failure_outcome(self, kind: str, error: BaseException
                        ) -> InterventionOutcome:
        """The outcome when check() itself fails: the most severe blocking
        action declared for the gate, else log_only."""
        names = self.blocking_policies_at(kind)
        return InterventionOutcome(
            triggered=bool(names),
            action=self._resolve_action([self.action_for(n) for n in names]),
            policy_names=names,
            score=0.0,
            reasons=(),
            event_kind=kind,
            event_seq_id=0,
            errors=(f"engine: {type(error).__name__}: {error}",),
        )

    @staticmethod
    def _resolve_action(triggered_actions: list[str]) -> str:
        """
        When multiple policies fire with different actions, pick the most
        severe. Order: abort_cycle > block > inject_message > intervene > log_only.
        """
        priority: dict[str, int] = {
            "abort_cycle": 4,
            "block": 3,
            "inject_message": 2,
            "intervene": 1,
            "log_only": 0,
        }
        if not triggered_actions:
            return "log_only"
        return max(triggered_actions, key=lambda a: priority.get(a, -1))

    def _resolve_inject(self, triggered_names: list[str]) -> dict:
        for name in triggered_names:
            if self.action_for(name) == "inject_message" and name in self._inject_configs:
                cfg = self._inject_configs[name]
                return {"role": cfg.get("role", "system"), "content": cfg.get("content", "")}
        return {"role": "system", "content": ""}

    def check(self, event: Any) -> InterventionOutcome:
        """
        Evaluate event against all policies. Returns outcome.
        Raises InterventionBlocked / InterventionAborted on severe actions.

        A block or abort_cycle policy whose signal raises counts as triggered:
        there is no default deny here, so to skip it would be to allow. A
        policy with another action does not trigger; its error is in errors.
        """
        if self._engine is None:
            return InterventionOutcome(
                triggered=False,
                action="log_only",
                policy_names=(),
                score=0.0,
                reasons=(),
                event_kind=getattr(event, "kind", ""),
                event_seq_id=int(getattr(event, "seq_id", 0)),
            )

        # __intervention_api_fix_v1__
        assessment: RiskAssessment = self._engine.assess(event)

        triggered_names: list[str] = list(assessment.triggered_rules)
        errors: tuple[str, ...] = tuple(
            f"{name}: {err}" for name, err in assessment.errored_rules
        )
        triggered_names.extend(
            name for name, _ in assessment.errored_rules
            if self.action_for(name) in BLOCKING_ACTIONS
        )

        if not triggered_names:
            return InterventionOutcome(
                triggered=False,
                action="log_only",
                policy_names=(),
                score=float(assessment.score),
                reasons=(),
                event_kind=getattr(event, "kind", ""),
                event_seq_id=int(getattr(event, "seq_id", 0)),
                errors=errors,
            )

        per_policy_actions: list[str] = [
            self.action_for(name) for name in triggered_names
        ]
        resolved: str = self._resolve_action(per_policy_actions)

        reasoning_str: str = str(getattr(assessment, "reasoning", "") or "")
        reasons_tuple: tuple[str, ...] = (
            tuple(s.strip() for s in reasoning_str.split(";") if s.strip())
            if reasoning_str else ()
        )

        outcome = InterventionOutcome(
            triggered=True,
            action=resolved,
            policy_names=tuple(triggered_names),
            score=float(assessment.score),
            reasons=reasons_tuple,
            event_kind=getattr(event, "kind", ""),
            event_seq_id=int(getattr(event, "seq_id", 0)),
            errors=errors,
        )

        if resolved == "inject_message":
            inject_data = self._resolve_inject(triggered_names)
            return InterventionOutcome(
                triggered=True,
                action=resolved,
                policy_names=tuple(triggered_names),
                score=float(assessment.score),
                reasons=reasons_tuple,
                event_kind=getattr(event, "kind", ""),
                event_seq_id=int(getattr(event, "seq_id", 0)),
                inject_role=inject_data.get("role", "system"),
                inject_content=inject_data.get("content", ""),
                errors=errors,
            )

        if resolved == "block":
            raise InterventionBlocked(outcome)
        if resolved == "abort_cycle":
            raise InterventionAborted(outcome)

        return outcome


__all__ = [
    "InterventionEngine",
    "InterventionOutcome",
    "InterventionError",
    "InterventionBlocked",
    "InterventionAborted",
]
