"""
NOUS Runtime v2 — Εκτέλεση (Ektelesi)
========================================
Event-driven execution engine for NOUS programs.
Zero-cost sleep for listener souls. Circuit breaker for cost control.
Sense caching for deduplication. Graceful shutdown.
"""
from __future__ import annotations

import asyncio
import contextvars  # __s118_u1_ctxvar_import_v1__
import logging
import signal
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Optional

import httpx

from intervention import InterventionError
from replay_store import EventStoreError

log = logging.getLogger("nous.runtime")

_ACTIVE_SOUL: contextvars.ContextVar[str] = contextvars.ContextVar(  # __s118_u1_ctxvar_def_v1__
    "nous_active_soul", default="unknown_soul"
)

TIER_COSTS: dict[str, dict[str, float]] = {
    "Tier0A": {"input_per_1k": 0.00025, "output_per_1k": 0.00125},
    "Tier0B": {"input_per_1k": 0.0005, "output_per_1k": 0.0025},
    "Tier1":  {"input_per_1k": 0.003, "output_per_1k": 0.015},
    "Tier2":  {"input_per_1k": 0.005, "output_per_1k": 0.025},
    "Tier3":     {"input_per_1k": 0.015, "output_per_1k": 0.075},
    "Groq":      {"input_per_1k": 0.0003, "output_per_1k": 0.001},
    "Together":  {"input_per_1k": 0.0005, "output_per_1k": 0.002},
    "Fireworks": {"input_per_1k": 0.0002, "output_per_1k": 0.0008},
    "Cerebras":  {"input_per_1k": 0.0001, "output_per_1k": 0.0004},
}


_RUNTIME_PRICING: Optional[Any] = None  # __s365_p3_runtime_pricing_v1__


class UnpriceableSoulModel(Exception):
    """A soul's declared model cannot be priced from the governed pricing table."""

    def __init__(self, reason: str, model: str, detail: str) -> None:
        self.reason = reason
        self.model = model
        self.detail = detail
        super().__init__(f"{reason}: soul model {model!r} {detail}")


@dataclass(frozen=True)
class SoulPrice:
    model: str
    canonical: str
    cost_per_1k_in: float
    cost_per_1k_out: float
    reasoning_multiplier: float
    staleness: str


def runtime_pricing() -> Any:
    global _RUNTIME_PRICING
    if _RUNTIME_PRICING is None:
        from pricing import load_pricing
        _RUNTIME_PRICING = load_pricing()
    return _RUNTIME_PRICING


def _priced_entry(model: str, table: Optional[Any]) -> tuple[str, Any, str]:
    from pricing import lifecycle_status, staleness_status
    source = table if table is not None else runtime_pricing()
    try:
        canonical, entry = source.resolve(model)
    except KeyError:
        raise UnpriceableSoulModel(
            "unpriceable", model, "is not in the pricing table"
        ) from None
    life, life_msg = lifecycle_status(entry)
    if life == "removed":
        raise UnpriceableSoulModel(
            "removed", model, f"was {life_msg} in the pricing table"
        )
    if entry.pricing_model == "per_hour":
        raise UnpriceableSoulModel(
            "per_hour", model, "is billed per hour, not per token"
        )
    stale, _stale_msg = staleness_status(entry, under_smt=False)
    if entry.pricing_model != "free" and (entry.input_per_1m is None or entry.output_per_1m is None):
        raise UnpriceableSoulModel(
            "unpriceable", model, "has no per-token prices in the pricing table"
        )
    return canonical, entry, stale


def resolve_soul_price(model: str, table: Optional[Any] = None) -> SoulPrice:
    canonical, entry, stale = _priced_entry(model, table)
    if entry.pricing_model == "free":
        return SoulPrice(model, canonical, 0.0, 0.0, 1.0, stale)
    return SoulPrice(
        model=model,
        canonical=canonical,
        cost_per_1k_in=float(entry.input_per_1m / 1000),
        cost_per_1k_out=float(entry.output_per_1m / 1000),
        reasoning_multiplier=float(entry.reasoning_token_multiplier),
        staleness=stale,
    )


def estimate_call_cost(est_input: int, est_output: int, tier: str, model: Optional[str]) -> float:
    if model is None:
        tier_info = TIER_COSTS.get(tier, TIER_COSTS["Tier1"])
        return (
            (est_input / 1000) * tier_info["input_per_1k"]
            + (est_output / 1000) * tier_info["output_per_1k"]
        )
    _, entry, _ = _priced_entry(model, None)
    if entry.pricing_model == "free":
        return 0.0
    return float((
        est_input * entry.input_per_1m
        + est_output * entry.output_per_1m * entry.reasoning_token_multiplier
    ) / 1_000_000)


class CircuitBreakerTripped(Exception):
    def __init__(self, soul_name: str, spent: float, ceiling: float) -> None:
        self.soul_name = soul_name
        self.spent = spent
        self.ceiling = ceiling
        super().__init__(
            f"Circuit breaker: {soul_name} pushed cycle cost to ${spent:.6f}, "
            f"ceiling is ${ceiling:.2f}"
        )


@dataclass
class CycleMetrics:
    cycle_id: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    total_cost: float = 0.0
    soul_costs: dict[str, float] = field(default_factory=dict)
    sense_calls: int = 0
    sense_cache_hits: int = 0
    messages_sent: int = 0
    circuit_broken: bool = False


class CostTracker:
    """Tracks cumulative cost within a single heartbeat cycle.
    Shared across all souls that execute in the same cycle cascade."""

    def __init__(self, ceiling: float) -> None:
        self._ceiling = ceiling
        self._spent = 0.0
        self._soul_costs: dict[str, float] = {}
        self._lock = asyncio.Lock()

    @property
    def spent(self) -> float:
        return self._spent

    @property
    def ceiling(self) -> float:
        return self._ceiling

    @property
    def remaining(self) -> float:
        return max(0.0, self._ceiling - self._spent)

    async def charge(self, soul_name: str, input_tokens: int, output_tokens: int, tier: str) -> float:
        tier_info = TIER_COSTS.get(tier, TIER_COSTS["Tier1"])
        cost = (
            (input_tokens / 1000) * tier_info["input_per_1k"]
            + (output_tokens / 1000) * tier_info["output_per_1k"]
        )
        async with self._lock:
            self._spent += cost
            self._soul_costs[soul_name] = self._soul_costs.get(soul_name, 0.0) + cost
            if self._spent > self._ceiling:
                raise CircuitBreakerTripped(soul_name, self._spent, self._ceiling)
        return cost

    async def pre_check(  # __s365_p3_pre_check_model_v1__
        self,
        soul_name: str,
        est_input: int,
        est_output: int,
        tier: str,
        model: Optional[str] = None,
    ) -> bool:
        est_cost = estimate_call_cost(est_input, est_output, tier, model)
        async with self._lock:
            return (self._spent + est_cost) <= self._ceiling

    def reset(self) -> CycleMetrics:
        metrics = CycleMetrics(
            total_cost=self._spent,
            soul_costs=dict(self._soul_costs),
        )
        self._spent = 0.0
        self._soul_costs.clear()
        return metrics


class SenseCache:
    """Deduplicates sense calls within a single instinct execution.
    Key = (tool_name, frozenset(args)). Cleared after each instinct run.
    # __sensecache_bypass_v1__
    When bypass=True every get() reports a miss so callers re-execute
    the underlying sense (required for deterministic replay capture)."""

    def __init__(self, bypass: bool = False) -> None:
        self._cache: dict[str, Any] = {}
        self._hits = 0
        self._misses = 0
        self._bypass = bool(bypass)

    def _make_key(self, tool_name: str, args: dict[str, Any]) -> str:
        sorted_args = tuple(sorted(
            ((k, self._freeze(v)) for k, v in args.items()),
            key=lambda x: x[0]
        ))
        return f"{tool_name}:{sorted_args}"

    def _freeze(self, val: Any) -> Any:
        if isinstance(val, dict):
            return tuple(sorted(val.items()))
        if isinstance(val, list):
            return tuple(val)
        return val

    def get(self, tool_name: str, args: dict[str, Any]) -> tuple[bool, Any]:
        if self._bypass:
            self._misses += 1
            return (False, None)
        key = self._make_key(tool_name, args)
        if key in self._cache:
            self._hits += 1
            return True, self._cache[key]
        self._misses += 1
        return False, None

    def put(self, tool_name: str, args: dict[str, Any], result: Any) -> None:
        key = self._make_key(tool_name, args)
        self._cache[key] = result

    def clear(self) -> tuple[int, int]:
        hits, misses = self._hits, self._misses
        self._cache.clear()
        self._hits = 0
        self._misses = 0
        return hits, misses


class _ChannelQueue(asyncio.Queue[Any]):
    def __init__(self, maxsize: int) -> None:
        super().__init__(maxsize=maxsize)
        self.ready = asyncio.Event()

    def put_nowait(self, item: Any) -> None:
        super().put_nowait(item)
        self.ready.set()

    def get_nowait(self) -> Any:
        item = super().get_nowait()
        if self.empty():
            self.ready.clear()
        return item


class Channel:
    """Named async channel with backpressure."""

    def __init__(self, name: str, maxsize: int = 100) -> None:
        self.name = name
        self._queue = _ChannelQueue(maxsize)
        self._total_sent = 0
        self._total_received = 0

    async def send(self, message: Any, timeout: float = 5.0) -> None:
        try:
            await asyncio.wait_for(self._queue.put(message), timeout=timeout)
            self._total_sent += 1
            log.debug(f"Channel [{self.name}]: sent ({self._queue.qsize()} queued)")
        except asyncio.TimeoutError:
            log.warning(f"Channel [{self.name}]: backpressure — send timeout after {timeout}s")
            raise

    async def wait_readable(self, timeout: float) -> bool:
        if timeout <= 0:
            return False
        try:
            async with asyncio.timeout(timeout):
                await self._queue.ready.wait()
            return not self._queue.empty()
        except asyncio.TimeoutError:
            return False

    def receive_nowait(self) -> Any:
        msg = self._queue.get_nowait()
        self._total_received += 1
        return msg

    async def receive(self, timeout: Optional[float] = None) -> Any:
        try:
            if timeout is not None:
                if timeout <= 0:
                    return None
                async with asyncio.timeout(timeout):
                    msg = await self._queue.get()
            else:
                msg = await self._queue.get()
            self._total_received += 1
            return msg
        except asyncio.TimeoutError:
            return None

    @property
    def pending(self) -> int:
        return self._queue.qsize()


class _WakeMessage:
    """The message a runner took to wake a listener, kept for the first
    listen of that cycle on the channel it came from. One holder a cycle,
    shared by the tasks the instinct starts, so it is taken once.
    # __s522_wake_message_v1__"""

    __slots__ = ("channels", "name", "message", "waiting")

    def __init__(self, channels: Any, name: str, message: Any) -> None:
        self.channels = channels
        self.name = name
        self.message = message
        self.waiting = True

    def take(self) -> Any:
        self.waiting = False
        message, self.message = self.message, None
        return message


_WAKE_MESSAGE: contextvars.ContextVar[Optional[_WakeMessage]] = (
    contextvars.ContextVar("nous_wake_message", default=None))


class ChannelRegistry:
    """Thread-safe registry of named channels."""

    def __init__(
        self, default_maxsize: int = 100, trace_ctx: Optional[Any] = None
    ) -> None:  # __s105_u2_chan_record_v1__
        self._channels: dict[str, Channel] = {}
        self._cross_routes: dict[tuple[str, str, str], tuple[Channel, type, type]] = {}
        self._delivery_owners: dict[asyncio.Task, SoulRunner] = {}
        self._default_maxsize = default_maxsize
        self._lock = asyncio.Lock()
        self._trace_ctx = trace_ctx

    async def get(self, name: str) -> Channel:
        async with self._lock:
            if name not in self._channels:
                self._channels[name] = Channel(name, self._default_maxsize)
            return self._channels[name]

    async def send_cross(self, route: tuple[str, str, str], message: Any) -> None:
        if route not in self._cross_routes:
            raise RuntimeError(f"Unbound cross-world route: {route}")
        channel, source, target = self._cross_routes[route]
        if type(message) is not source:
            raise TypeError("Unexpected cross-world message class")
        parcel = target.model_validate(message.model_dump(mode="python"), strict=True)
        self._record_send(message)
        await channel.send(parcel)

    def _record_send(self, message: Any) -> None:
        if self._trace_ctx is not None:  # __s105_u2_chan_record_v1__
            self._trace_ctx.record_message(  # __s118_u1_ctxvar_readsite_v1__
                _ACTIVE_SOUL.get(), 0, action=type(message).__name__
            )

    async def send(self, name: str, message: Any) -> None:
        self._record_send(message)
        ch = await self.get(name)
        await ch.send(message)

    async def receive(self, name: str, timeout: Optional[float] = None) -> Any:
        woke = _WAKE_MESSAGE.get()  # __s522_wake_message_v1__
        if (woke is not None and woke.waiting
                and woke.channels is self and woke.name == name):
            return woke.take()
        task = asyncio.current_task()
        owner = self._delivery_owners.get(task) if task is not None else None
        if owner is None:
            ch = await self.get(name)
            return await ch.receive(timeout=timeout)
        if owner._stopping():
            raise asyncio.CancelledError
        owner._channel_wait = task
        try:
            ch = await self.get(name)
            if owner._stopping():
                raise asyncio.CancelledError
            return await ch.receive(timeout=timeout)
        finally:
            owner._channel_wait = None


class SenseExecutor:
    """Executes sense calls via httpx or registered tool functions.
    Integrates with SenseCache for deduplication."""

    def __init__(self, cache: SenseCache) -> None:
        self._cache = cache
        self._tools: dict[str, Callable[..., Coroutine[Any, Any, Any]]] = {}
        self._http_client: Optional[httpx.AsyncClient] = None

    def register_tool(self, name: str, func: Callable[..., Coroutine[Any, Any, Any]]) -> None:
        self._tools[name] = func

    async def _get_http(self) -> httpx.AsyncClient:
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    async def call(self, tool_name: str, args: dict[str, Any]) -> Any:
        cached, result = self._cache.get(tool_name, args)
        if cached:
            log.debug(f"Sense [{tool_name}]: cache hit")
            return result

        if tool_name in self._tools:
            result = await self._tools[tool_name](**args)
        elif tool_name == "http_get":
            client = await self._get_http()
            url = args.get("url", args.get("_pos_0", ""))
            resp = await client.get(str(url))
            result = resp.json() if "json" in resp.headers.get("content-type", "") else resp.text
        else:
            log.warning(f"Sense [{tool_name}]: no handler registered, returning None")
            result = None

        self._cache.put(tool_name, args, result)
        return result

    async def close(self) -> None:
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()


@dataclass
class SoulWakeStrategy:
    HEARTBEAT = "heartbeat"
    LISTENER = "listener"


class SoulRunner:
    """Manages a single soul's lifecycle.
    Entrypoint souls wake on heartbeat. Listener souls wake on message."""

    def __init__(
        self,
        name: str,
        wake_strategy: str,
        instinct_fn: Callable[..., Coroutine[Any, Any, None]],
        heal_fn: Callable[[Exception], Coroutine[Any, Any, bool | None]],
        listen_channel: Optional[str] = None,
        heartbeat_seconds: float = 300.0,
        tier: str = "Tier1",
        cost_tracker: Optional[CostTracker] = None,
        sense_cache: Optional[SenseCache] = None,
        model: Optional[str] = None,  # __s365_p3_runner_model_v1__
        *,
        delivery_fn: Optional[Callable[[Any], Coroutine[Any, Any, None]]] = None,
    ) -> None:
        self._delivery = delivery_fn
        self._supervisor: Optional[_ListenerSupervisor] = None
        self._direct_running = False
        self._raise_unhandled = False
        self._channel_wait: Optional[asyncio.Task] = None
        self._claims = 0
        self._active_deliveries = 0
        self._admission_error: Optional[str] = None
        self._interrupted_deliveries = 0
        self.name = name
        self.wake_strategy = wake_strategy
        self._instinct = instinct_fn
        self._heal = heal_fn
        self._listen_channel = listen_channel
        self._heartbeat = heartbeat_seconds
        self._tier = tier
        self._model = model  # __s365_p3_runner_refuse_v1__
        if model is not None:
            resolve_soul_price(model)
        self._cost_tracker = cost_tracker
        self._sense_cache = sense_cache
        self._alive = True
        self._cycle_count = 0
        self._last_latency_ms: float = 0.0
        self._immune_engine: Optional[Any] = None
        self._dream_engine: Optional[Any] = None
        self._telemetry_engine: Optional[Any] = None
        self._hot_reload_engine: Optional[Any] = None
        self._symbiosis_engine: Optional[Any] = None
        self._metabolism_engine: Optional[Any] = None
        self._consciousness_engine: Optional[Any] = None
        self._shutdown_event: Optional[asyncio.Event] = None

    def set_shutdown_event(self, event: asyncio.Event) -> None:
        self._shutdown_event = event

    async def run(self, channels: ChannelRegistry) -> None:
        if self._supervisor is not None or self._direct_running:
            raise RuntimeError("runner already owned")
        self._direct_running = True
        try:
            await self._run_loop(channels)
        finally:
            self._direct_running = False

    def _lost_log(self, error: Optional[Exception] = None) -> str:
        """Why this soul can no longer be recorded: what its event log says,
        or an error of the log itself. Empty while it can, and in a world
        that does not record.  # __s526_lost_log_v1__"""
        owner = getattr(self._instinct, "__self__", None)
        ctx = getattr(getattr(owner, "_runtime", None), "replay_ctx", None)
        why = getattr(getattr(ctx, "store", None), "broken", "")
        return why or (str(error) if isinstance(error, EventStoreError) else "")

    def _end_unrecorded(self, why: str) -> None:
        """The end of a soul whose event log takes no more events. It is not
        a fault to mend: no heal rule and no immune engine is given it."""
        self._alive = False
        log.critical(f"Soul [{self.name}]: stopped, its event log takes no "
                     f"more events: {why}")

    async def _run_loop(self, channels: ChannelRegistry) -> None:
        log.info(f"Soul [{self.name}]: started ({self.wake_strategy})")
        while self._alive:
            lost = self._lost_log()
            if lost:  # broken by another soul, or after a policy's stop
                self._end_unrecorded(lost)
                if self._raise_unhandled:
                    raise EventStoreError(lost)
                break
            if self._shutdown_event and self._shutdown_event.is_set():
                log.info(f"Soul [{self.name}]: shutdown signal received")
                break

            try:
                if self.wake_strategy == SoulWakeStrategy.HEARTBEAT:
                    await self._run_heartbeat_cycle()
                else:
                    await self._run_listener_cycle(channels)
                    await asyncio.sleep(0)
            except InterventionError as stop:  # __s525_policy_stop_v1__
                # A policy's stop is not a fault: no heal rule, no immune
                # engine. The cycle ends and the soul wakes as it would.
                log.warning(f"Soul [{self.name}]: cycle ended by a policy: {stop}")
                if self.wake_strategy == SoulWakeStrategy.HEARTBEAT and not self._lost_log():
                    await self._sleep_or_shutdown(self._heartbeat)
            except CircuitBreakerTripped as cb:
                log.warning(f"Soul [{self.name}]: {cb}")
                if self.wake_strategy == SoulWakeStrategy.HEARTBEAT:
                    await self._sleep_or_shutdown(self._heartbeat)
            except asyncio.CancelledError:
                log.info(f"Soul [{self.name}]: cancelled")
                break
            except Exception as e:
                log.error(f"Soul [{self.name}]: fatal error in run loop: {e}")
                lost = self._lost_log(e)
                recovered = False if lost else await self._heal(e)
                lost = lost or self._lost_log()  # a retry can meet it too
                if lost:
                    self._end_unrecorded(lost)
                    if self._raise_unhandled:
                        raise
                    break
                if not recovered and self._immune_engine:
                    log.info(f"Soul [{self.name}]: heal failed, trying immune system")
                    try:
                        immune_ok, immune_result = await self._immune_engine.handle_error(
                            self.name, e, {"cycle_count": self._cycle_count}
                        )
                        if immune_ok:
                            self._immune_recoveries = getattr(self, '_immune_recoveries', 0) + 1
                            backoff = min(2 ** self._immune_recoveries, self._heartbeat)
                            log.info(f"Soul [{self.name}]: immune recovery succeeded — backoff {backoff}s before retry")
                            await self._sleep_or_shutdown(backoff)
                            recovered = True
                    except Exception as ie:
                        log.error(f"Soul [{self.name}]: immune engine error: {ie}")
                if recovered is None:  # __s523_retry_exhausted_v1__ a rule matched, its retries failed
                    log.warning(f"Soul [{self.name}]: did not recover, retries used up; next cycle")
                    if self.wake_strategy == SoulWakeStrategy.HEARTBEAT:
                        await self._sleep_or_shutdown(self._heartbeat)
                elif not recovered:
                    log.critical(f"Soul [{self.name}]: unrecoverable, stopping")
                    self._alive = False
                    if self._raise_unhandled:
                        raise

        log.info(f"Soul [{self.name}]: stopped after {self._cycle_count} cycles")

    async def _run_heartbeat_cycle(self) -> None:
        if self._sense_cache:
            self._sense_cache.clear()

        _t0 = time.time()
        await self._instinct()
        _latency_ms = (time.time() - _t0) * 1000
        self._cycle_count += 1
        self._last_latency_ms = _latency_ms
        log.info(f"Soul [{self.name}]: cycle {self._cycle_count} complete ({_latency_ms:.0f}ms)")
        if hasattr(self, '_telemetry_engine') and self._telemetry_engine and self._telemetry_engine.enabled:
            _tspan = self._telemetry_engine.start_span(
                kind=__import__('telemetry_engine').SpanKind.CYCLE,
                soul_name=self.name,
                cycle_count=self._cycle_count,
                latency_ms=round(_latency_ms, 2),
                wake_strategy=self.wake_strategy,
            )
            _tspan.end_time = time.time()
            _tspan.start_time = _t0
            import asyncio as _aio
            _aio.ensure_future(self._telemetry_engine.record(_tspan))
        if hasattr(self, '_dream_engine') and self._dream_engine:
            self._dream_engine.mark_active(self.name)
        await self._sleep_or_shutdown(self._heartbeat)

    async def _run_listener_cycle(self, channels: ChannelRegistry) -> None:
        if not self._listen_channel:
            log.error(f"Soul [{self.name}]: listener with no channel, falling back to heartbeat")
            await self._sleep_or_shutdown(self._heartbeat)
            return

        ch = await channels.get(self._listen_channel)
        log.debug(f"Soul [{self.name}]: waiting on channel [{self._listen_channel}]")

        local = isinstance(channels, ChannelRegistry) and isinstance(ch, Channel)
        if local:
            if self._delivery is not None:
                if self._stopping():
                    return
                if self._supervisor is not None and self._supervisor.owner is asyncio.current_task():
                    self._channel_wait = self._supervisor.owner
            try:
                if not await ch.wait_readable(self._heartbeat):
                    return
            finally:
                self._channel_wait = None
            if self._stopping():
                return

        deferred = local and self._delivery is not None
        if not deferred:
            msg = await ch.receive(timeout=self._heartbeat)
            if msg is None:
                return

        self._active_deliveries += 1
        try:
            if not deferred and self._sense_cache:
                self._sense_cache.clear()
            supervisor = self._supervisor if deferred else None
            supervised = supervisor is not None and supervisor.owner is asyncio.current_task()
            try:
                if supervised:
                    supervisor.admitting = True
                try:
                    allowed = await self._admit_listener()
                finally:
                    if supervised:
                        supervisor.admitting = False
            except Exception as exc:
                if not deferred:
                    raise
                if supervised and supervisor.closed:
                    return
                self._admission_error = type(exc).__name__
                self._alive = False
                log.error("Soul [%s]: admission failed (%s), listener stopped before claim",
                          self.name, self._admission_error)
                return
            if supervised and supervisor.closed:
                return
            if allowed:
                if deferred:
                    if self._stopping() or not ch.pending:
                        return
                    if self._sense_cache:
                        self._sense_cache.clear()
                    try:
                        msg = ch.receive_nowait()
                    except asyncio.QueueEmpty:
                        return
                    if msg is None:
                        return
                self._claims += 1
                task = asyncio.current_task() if deferred else None
                if task is None:
                    await self._process_woken(channels, msg)
                else:
                    previous = channels._delivery_owners.get(task)
                    channels._delivery_owners[task] = self
                    try:
                        await self._process_listener_message(msg)
                    finally:
                        if previous is None:
                            channels._delivery_owners.pop(task, None)
                        else:
                            channels._delivery_owners[task] = previous
                return
        finally:
            self._active_deliveries -= 1

        if deferred:
            log.warning("Soul [%s]: admission denied, delaying next check", self.name)
            await self._sleep_or_shutdown(max(.01, self._heartbeat))
        else:
            log.warning("Soul [%s]: pre-check failed, skipping", self.name)

    def _stopping(self) -> bool:
        task = asyncio.current_task()
        if task is not None and task.cancelling():
            raise asyncio.CancelledError
        return not self._alive or (self._shutdown_event is not None and self._shutdown_event.is_set())

    async def _admit_listener(self) -> bool:
        if self._cost_tracker is None:
            return True
        return await self._cost_tracker.pre_check(self.name, 500, 200, self._tier, self._model)  # __s365_p3_pre_check_call_v1__

    async def _process_woken(self, channels: Any, msg: Any) -> None:
        """Run a cycle whose instinct listens for itself: its first listen on
        the wake channel gets the message that woke it."""
        woke = _WakeMessage(channels, self._listen_channel or "", msg)
        token = _WAKE_MESSAGE.set(woke)
        try:
            await self._process_listener_message(msg)
        finally:
            _WAKE_MESSAGE.reset(token)
            if woke.waiting:
                woke.take()
                log.warning("Soul [%s]: the cycle did not read the message on "
                            "[%s] that woke it", self.name, woke.name)

    async def _process_listener_message(self, msg: Any) -> None:
        _t0 = time.time()
        if self._delivery is None:
            await self._instinct()
        else:
            try:
                await self._delivery(msg)
            except asyncio.CancelledError:
                self._interrupted_deliveries += 1
                log.warning("Soul [%s]: delivery cancelled after claim, effects uncertain", self.name)
                raise
        _latency_ms = (time.time() - _t0) * 1000
        self._cycle_count += 1
        self._last_latency_ms = _latency_ms
        log.info(f"Soul [{self.name}]: cycle {self._cycle_count} complete (message-driven, {_latency_ms:.0f}ms)")

    async def _sleep_or_shutdown(self, seconds: float) -> None:
        if self._shutdown_event:
            try:
                await asyncio.wait_for(self._shutdown_event.wait(), timeout=seconds)
            except asyncio.TimeoutError:
                pass
        else:
            await asyncio.sleep(seconds)

    def stop(self) -> None:
        self._alive = False
        if self._supervisor is not None:
            self._supervisor.stop()
        waiter = self._channel_wait
        if waiter is not None and not waiter.done() and not waiter.cancelling():
            waiter.cancel()


@dataclass(frozen=True, eq=False)
class RecoveryTicket:
    name: str
    episode: int
    revision: int
    channel: str


@dataclass(frozen=True)
class ListenerStatus:
    state: str
    episode: int
    revision: int
    accepted: int
    starts: int
    last_error: Optional[str]
    claims: int
    interruptions: int
    completed: int
    ticket: Optional[RecoveryTicket]


@dataclass(frozen=True)
class PendingAdmission:
    name: str
    owner_id: int
    registered: bool


class _ListenerSupervisor:
    def __init__(self, runtime: NousRuntime, runner: SoulRunner) -> None:
        self.runtime = runtime
        self.runner = runner
        self.loop = asyncio.get_running_loop()
        self.owner: Optional[asyncio.Task] = None
        self.wake = asyncio.Event()
        self.state = "new"
        self.ticket: Optional[RecoveryTicket] = None
        self.requested: Optional[RecoveryTicket] = None
        self.episode = 0
        self.revision = 0
        self.starts = 0
        self.accepted = 0
        self.last_error: Optional[str] = None
        self.closed = False
        self.admitting = False
        runtime._listener_sequence += 1
        self.owner_id = runtime._listener_sequence

    def stop(self) -> None:
        if self.closed:
            return
        self.closed = True
        owner = self.owner
        if self.admitting and owner is not None and not owner.done():
            self.state = "stopping"
            self.runtime._pending_admissions[self.owner_id] = self
            owner.add_done_callback(self._forget_pending)
            if not owner.cancelling():
                owner.cancel()
        self.ticket = None
        self.wake.set()

    def _forget_pending(self, task: asyncio.Task) -> None:
        self.runtime._pending_admissions.pop(self.owner_id, None)

    def rebound(self) -> None:
        self.revision += 1
        self.ticket = None

    def eligible(self) -> bool:
        r = self.runner
        owner = getattr(r._instinct, "__self__", None)
        return (
            not self.closed and not self.runtime._shutdown.is_set()
            and self.owner is not None and not self.owner.done() and not self.owner.cancelling()
            and r._supervisor is self and self.runtime._listener(r.name) is r
            and not r._alive and r._admission_error is not None
            and not r._active_deliveries and not r._interrupted_deliveries
            and r.wake_strategy == SoulWakeStrategy.LISTENER and bool(r._listen_channel)
            and owner is not None and getattr(owner, "_runtime", None) is self.runtime
            and getattr(r._delivery, "__self__", None) is owner
            and getattr(r._heal, "__self__", None) is owner
        )

    def status(self) -> ListenerStatus:
        if asyncio.get_running_loop() is not self.loop:
            raise RuntimeError("inspect on the runtime event loop")
        r = self.runner
        available = self.state == "faulted" and self.eligible()
        if available and self.ticket is None:
            self.ticket = RecoveryTicket(r.name, self.episode, self.revision, r._listen_channel)
        return ListenerStatus(self.state, self.episode, self.revision, self.accepted,
                              self.starts, self.last_error, r._claims, r._interrupted_deliveries,
                              r._cycle_count, self.ticket if available else None)

    def valid(self, ticket: Optional[RecoveryTicket]) -> bool:
        return (ticket is not None and ticket is self.ticket and ticket.episode == self.episode
                and ticket.revision == self.revision and ticket.channel == self.runner._listen_channel
                and ticket.name == self.runner.name and self.eligible())

    def request(self, ticket: RecoveryTicket) -> bool:
        if asyncio.get_running_loop() is not self.loop or self.state != "faulted" or not self.valid(ticket):
            return False
        self.state = "requested"
        self.accepted += 1
        self.requested = ticket
        self.wake.set()
        return True

    async def run(self) -> None:
        if self.owner is not None:
            raise RuntimeError("listener already supervised")
        self.owner = asyncio.current_task()
        r = self.runner
        try:
            while not self.closed and not self.runtime._shutdown.is_set() and r._alive:
                self.state = "running"
                self.starts += 1
                await r._run_loop(self.runtime.channels)
                if r._admission_error is not None:
                    self.episode += 1
                    self.last_error = r._admission_error
                while self.eligible():
                    self.state = "faulted"
                    self.wake.clear()
                    await self.wake.wait()
                    request, self.requested = self.requested, None
                    if not self.valid(request):
                        continue
                    self.ticket = None
                    r._admission_error = None
                    r._alive = True
                    break
                else:
                    return
        finally:
            self.closed = True
            self.state = "closed"
            self.ticket = self.requested = None


class NousRuntime:
    """Top-level runtime orchestrator.
    Manages soul lifecycle, channels, cost tracking, graceful shutdown."""

    def __init__(
        self,
        world_name: str = "Unknown",
        heartbeat_seconds: float = 300.0,
        cost_ceiling: float = 0.10,
        channel_maxsize: int = 100,
        replay_config: Optional[Any] = None,
        trace_config: Optional[Any] = None,  # __s105_u1_trace_ctx_v1__
    ) -> None:
        # __replay_phase_b_wired__
        self.world_name = world_name
        self.heartbeat_seconds = heartbeat_seconds
        self.cost_ceiling = cost_ceiling

        self.trace_config = trace_config  # __s105_u2_chan_record_v1__
        self.trace_ctx: Any = self._build_trace_ctx(trace_config)
        self.channels = ChannelRegistry(
            default_maxsize=channel_maxsize, trace_ctx=self.trace_ctx
        )
        self.cost_tracker = CostTracker(ceiling=cost_ceiling)

        # Replay wiring — always create a context (mode="off" = no-op when disabled).
        self.replay_config = replay_config
        self.replay_ctx: Any = self._build_replay_ctx(replay_config)
        _replay_active = bool(
            replay_config is not None
            and getattr(replay_config, "enabled", False)
            and getattr(replay_config, "mode", "off") != "off"
        )

        # SenseCache bypass when replay is active so every sense call
        # actually executes and produces a replay event.
        if _replay_active:
            self.sense_cache = SenseCache(bypass=True)
        else:
            self.sense_cache = SenseCache()
        self.sense_executor = SenseExecutor(cache=self.sense_cache)

        self._runners: list[SoulRunner] = []
        self._runner_group: Optional[asyncio.TaskGroup] = None
        self._listener_sequence = 0
        self._pending_admissions: dict[int, _ListenerSupervisor] = {}
        self._shutdown = asyncio.Event()
        self._cycle_id = 0
        self._metrics_history: list[CycleMetrics] = []
        self._mitosis_engine: Optional[Any] = None
        self._immune_engine: Optional[Any] = None
        self._dream_engine: Optional[Any] = None
        self._telemetry_engine: Optional[Any] = None
        self._symbiosis_engine: Optional[Any] = None
        self._metabolism_engine: Optional[Any] = None
        self._consciousness_engine: Optional[Any] = None
        self._hot_reload_engine: Optional[Any] = None

    @staticmethod
    def _build_replay_ctx(replay_config: Optional[Any]) -> Any:
        """Build a ReplayContext; returns a no-op context when disabled or unavailable."""
        try:
            from replay_runtime import build_context
        except Exception:
            class _NullCtx:
                mode = "off"
                def now(self, soul: str = "runtime", cycle: int = 0) -> float:
                    import time as _t
                    return _t.time()
                def rand(self, soul: str = "runtime", cycle: int = 0) -> float:
                    import random as _r
                    return _r.random()
                def randint(self, low: int, high: int, soul: str = "runtime", cycle: int = 0) -> int:
                    import random as _r
                    return _r.randint(low, high)
                def llm_seed(self, soul: str, cycle: int, prompt_hash: str) -> int:
                    return 0
                async def record_or_replay_sense(self, soul, cycle, sense_name, args, execute):
                    return await execute()
                def ask_llm(self, soul, cycle, provider, model, messages, temperature, caller):
                    return messages
                def record_memory_write(self, soul, cycle, field, old, new) -> None:
                    return None
                def record_cycle_start(self, soul, cycle) -> None:
                    return None
                def record_cycle_end(self, soul, cycle, status: str = "ok") -> None:
                    return None
                def close(self) -> None:
                    return None
            return _NullCtx()

        if replay_config is None or not getattr(replay_config, "enabled", False):
            return build_context(mode="off")

        return build_context(
            mode=getattr(replay_config, "mode", "off"),
            path=getattr(replay_config, "path", None),
            fsync=getattr(replay_config, "fsync", "every_event"),
            seed_base=getattr(replay_config, "seed_base", 0),
        )

    @staticmethod
    def _build_trace_ctx(trace_config: Optional[Any]) -> Any:
        """Return a conformance trace context; a no-op when disabled.

        When trace_config is None (the default) this returns a null
        context whose record_* methods do nothing, so the runtime is
        byte-for-byte unchanged. A live context (wired in U2) carries a
        nous_trace recorder and observes message sends only.
        """
        if trace_config is None:
            class _NullTraceCtx:
                enabled = False
                recorder = None
                def record_message(self, *args: Any, **kwargs: Any) -> None:
                    return None
                def finalize(self, *args: Any, **kwargs: Any) -> Any:
                    return None
            return _NullTraceCtx()
        return trace_config

    def _listener(self, name: str) -> Optional[SoulRunner]:
        matches = [r for r in self._runners if r.name == name]
        return matches[0] if len(matches) == 1 else None

    def pending_admissions(self) -> tuple[PendingAdmission, ...]:
        """Stopped local admission owners that have not yet exited, including removals."""
        loop = asyncio.get_running_loop()
        rows = []
        for supervisor in self._pending_admissions.values():
            if supervisor.loop is not loop:
                raise RuntimeError("inspect on the runtime event loop")
            owner = supervisor.owner
            if owner is not None and not owner.done():
                runner = supervisor.runner
                rows.append(PendingAdmission(runner.name, supervisor.owner_id,
                                             any(r is runner for r in self._runners)))
        return tuple(rows)

    def listener_status(self, name: str) -> Optional[ListenerStatus]:
        runner = self._listener(name)
        if runner is None or runner._supervisor is None:
            return None
        return runner._supervisor.status()

    def request_listener_recovery(self, ticket: RecoveryTicket) -> bool:
        if type(ticket) is not RecoveryTicket:
            return False
        runner = self._listener(ticket.name)
        if runner is None or runner._supervisor is None:
            return False
        return runner._supervisor.request(ticket)

    def _start_runner(self, runner: SoulRunner) -> None:
        group = self._runner_group
        if group is None:
            asyncio.create_task(runner.run(self.channels))
        elif (runner.wake_strategy == SoulWakeStrategy.LISTENER and runner._delivery is not None
              and isinstance(self.channels, ChannelRegistry)):
            if runner._direct_running or runner._supervisor is not None:
                raise RuntimeError("runner already owned")
            runner._supervisor = _ListenerSupervisor(self, runner)
            group.create_task(runner._supervisor.run())
        else:
            group.create_task(runner.run(self.channels))

    def add_soul(self, runner: SoulRunner) -> None:
        runner.set_shutdown_event(self._shutdown)
        runner._cost_tracker = self.cost_tracker
        runner._sense_cache = self.sense_cache
        runner._immune_engine = self._immune_engine
        runner._telemetry_engine = self._telemetry_engine
        self._runners.append(runner)

    def remove_soul(self, name: str) -> bool:
        for i, runner in enumerate(self._runners):
            if runner.name == name:
                runner.stop()
                self._runners.pop(i)
                log.info(f"Soul [{name}]: removed from runtime ({len(self._runners)} remaining)")
                return True
        log.warning(f"Soul [{name}]: not found in runtime for removal")
        return False

    def register_sense(self, name: str, func: Callable[..., Coroutine[Any, Any, Any]]) -> None:
        self.sense_executor.register_tool(name, func)

    async def run(self, *, install_signal_handlers: bool = True) -> None:
        if self._runner_group is not None:
            raise RuntimeError("runtime already running")
        log.info(f"═══ NOUS Runtime v2 — {self.world_name} ═══")
        log.info(f"  Heartbeat:     {self.heartbeat_seconds}s")
        log.info(f"  Cost ceiling:  ${self.cost_ceiling:.2f}/cycle")
        log.info(f"  Souls:         {len(self._runners)}")
        for r in self._runners:
            log.info(f"    [{r.name}] strategy={r.wake_strategy}")

        if install_signal_handlers:
            loop = asyncio.get_running_loop()
            for sig_name in ("SIGINT", "SIGTERM"):
                try:
                    loop.add_signal_handler(
                        getattr(signal, sig_name),
                        self._handle_shutdown,
                    )
                except (NotImplementedError, AttributeError):
                    pass

        for runner in self._runners:
            if self._immune_engine and runner._immune_engine is None:
                runner._immune_engine = self._immune_engine

        if self._dream_engine:
            async def _check_dream_cache(**kwargs):
                soul_name = kwargs.get("soul", "")
                query = kwargs.get("query", "")
                if not self._dream_engine or not soul_name:
                    return ""
                insight = self._dream_engine.check_cache(soul_name, query)
                if insight:
                    return insight.precomputed_result
                return ""
            self.sense_executor.register_tool("check_dream_cache", _check_dream_cache)
            self.sense_executor.register_tool("dream_cache", _check_dream_cache)

        try:
            async with asyncio.TaskGroup() as tg:
                self._runner_group = tg
                for runner in self._runners:
                    self._start_runner(runner)
                tg.create_task(self._heartbeat_cost_reset())
                if self._mitosis_engine:
                    tg.create_task(self._mitosis_engine.run())
                if self._immune_engine:
                    tg.create_task(self._immune_engine.run())
                if self._dream_engine:
                    tg.create_task(self._dream_engine.run())
                if self._telemetry_engine:
                    tg.create_task(self._telemetry_engine.run())
                if self._consciousness_engine:
                    tg.create_task(self._consciousness_engine.run())
                if self._metabolism_engine:
                    tg.create_task(self._metabolism_engine.run())
                if self._symbiosis_engine:
                    tg.create_task(self._symbiosis_engine.run())
                if self._hot_reload_engine:
                    tg.create_task(self._hot_reload_engine.run())
        except* CircuitBreakerTripped as eg:
            for exc in eg.exceptions:
                log.warning(f"Circuit breaker ended cycle: {exc}")
        except* asyncio.CancelledError:
            log.info("Runtime cancelled")
        finally:
            self._runner_group = None
            await self.sense_executor.close()
            log.info("═══ NOUS Runtime shutdown complete ═══")

    async def _heartbeat_cost_reset(self) -> None:
        while not self._shutdown.is_set():
            try:
                await asyncio.wait_for(self._shutdown.wait(), timeout=self.heartbeat_seconds)
                break
            except asyncio.TimeoutError:
                metrics = self.cost_tracker.reset()
                self._cycle_id += 1
                metrics.cycle_id = self._cycle_id
                self._metrics_history.append(metrics)
                if len(self._metrics_history) > 1000:
                    self._metrics_history = self._metrics_history[-500:]
                hits, misses = self.sense_cache.clear()
                log.info(  # __s387_cycle_summary_copy_v1__
                    f"Cycle {self._cycle_id} summary: "
                    f"spend=not-metered pre_check_ceiling=${self.cost_ceiling:.2f} "
                    f"sense_cache={hits}hit/{misses}miss"
                )

    def _handle_shutdown(self) -> None:
        log.info("Shutdown signal received")
        self._shutdown.set()
        if self._mitosis_engine:
            self._mitosis_engine.stop()
        if self._immune_engine:
            self._immune_engine.stop()
        if self._dream_engine:
            self._dream_engine.stop()
        if self._telemetry_engine:
            self._telemetry_engine.stop()
        if self._consciousness_engine:
            self._consciousness_engine.stop()
        if self._metabolism_engine:
            self._metabolism_engine.stop()
        if self._symbiosis_engine:
            self._symbiosis_engine.stop()
        if self._hot_reload_engine:
            self._hot_reload_engine.stop()
        for runner in self._runners:
            runner.stop()

    async def shutdown(self) -> None:
        self._handle_shutdown()


def determine_wake_strategies(
    souls: list[str],
    routes: list[tuple[str, str]],
) -> dict[str, str]:
    """Analyze nervous_system routes to classify souls.
    Souls with no incoming routes = entrypoint (heartbeat).
    Souls with incoming routes = listener (message-driven)."""
    has_incoming: set[str] = set()
    for src, tgt in routes:
        has_incoming.add(tgt)

    strategies: dict[str, str] = {}
    for soul in souls:
        if soul in has_incoming:
            strategies[soul] = SoulWakeStrategy.LISTENER
        else:
            strategies[soul] = SoulWakeStrategy.HEARTBEAT
    return strategies


def determine_listen_channels(
    soul_name: str,
    routes: list[tuple[str, str]],
) -> Optional[str]:
    """Find the primary listen channel for a listener soul.
    Returns the first source that routes into this soul."""
    for src, tgt in routes:
        if tgt == soul_name:
            return src
    return None


class DistributedChannelBridge:
    """Wraps DistributedChannelRegistry with the same interface as ChannelRegistry.
    SoulRunner calls .get(), .send(), .receive() — this bridges to TCP transport."""

    def __init__(self, dist_registry: Any) -> None:
        self._dist = dist_registry
        self._local_channels: dict[str, Channel] = {}
        self._lock = asyncio.Lock()

    async def get(self, name: str) -> Channel:
        async with self._lock:
            if name not in self._local_channels:
                ch = Channel(name)
                self._local_channels[name] = ch
            return self._local_channels[name]

    async def send(self, name: str, message: Any) -> None:
        await self._dist.send(name, message)

    async def receive(self, name: str, timeout: Optional[float] = None) -> Any:
        return await self._dist.receive(name, timeout=timeout)


class DistributedRuntime(NousRuntime):
    """NousRuntime subclass for multi-machine execution.
    Replaces local ChannelRegistry with TCP-backed DistributedChannelRegistry."""

    def __init__(
        self,
        world_name: str = "Unknown",
        heartbeat_seconds: float = 300.0,
        cost_ceiling: float = 0.10,
        channel_maxsize: int = 100,
        node_name: str = "local",
        node_host: str = "0.0.0.0",
        node_port: int = 9100,
        topology: Optional[list[Any]] = None,
        local_souls: Optional[list[str]] = None,
    ) -> None:
        super().__init__(
            world_name=world_name,
            heartbeat_seconds=heartbeat_seconds,
            cost_ceiling=cost_ceiling,
            channel_maxsize=channel_maxsize,
        )
        self.node_name = node_name
        self.node_host = node_host
        self.node_port = node_port
        self._topology_nodes = topology or []
        self._local_soul_names = local_souls or []
        self._dist_registry: Optional[Any] = None
        self._bridge: Optional[DistributedChannelBridge] = None

    def _build_dist_registry(self) -> None:
        from distributed import DistributedChannelRegistry, NodeInfo
        nodes = []
        for n in self._topology_nodes:
            if isinstance(n, dict):
                nodes.append(NodeInfo(
                    name=n["name"],
                    host=n["host"],
                    port=n.get("port", 9100),
                    souls=n.get("souls", []),
                ))
            elif isinstance(n, NodeInfo):
                nodes.append(n)
            else:
                nodes.append(n)
        self._dist_registry = DistributedChannelRegistry(
            local_node=self.node_name,
            local_souls=self._local_soul_names,
            topology=nodes,
        )
        self._bridge = DistributedChannelBridge(self._dist_registry)
        self.channels = self._bridge

    def set_route_map(self, routes: list[tuple[str, str]], speak_channels: dict[str, str]) -> None:
        if self._dist_registry:
            self._dist_registry.set_route_map(routes, speak_channels)

    async def run(self) -> None:
        self._build_dist_registry()

        log.info(f"═══ NOUS Distributed Runtime — {self.world_name} ═══")
        log.info(f"  Node:          {self.node_name}")
        log.info(f"  Listen:        {self.node_host}:{self.node_port}")
        log.info(f"  Heartbeat:     {self.heartbeat_seconds}s")
        log.info(f"  Cost ceiling:  ${self.cost_ceiling:.2f}/cycle")
        log.info(f"  Local souls:   {self._local_soul_names}")
        log.info(f"  Cluster nodes: {len(self._topology_nodes)}")

        await self._dist_registry.start(self.node_host, self.node_port)

        loop = asyncio.get_running_loop()
        for sig_name in ("SIGINT", "SIGTERM"):
            try:
                loop.add_signal_handler(
                    getattr(signal, sig_name),
                    self._handle_shutdown,
                )
            except (NotImplementedError, AttributeError):
                pass

        connection_results = await self._dist_registry.connect_all()
        for name, ok in connection_results.items():
            status = "connected" if ok else "FAILED"
            log.info(f"  → {name}: {status}")

        try:
            async with asyncio.TaskGroup() as tg:
                for runner in self._runners:
                    tg.create_task(runner.run(self.channels))
                tg.create_task(self._heartbeat_cost_reset())
        except* CircuitBreakerTripped as eg:
            for exc in eg.exceptions:
                log.warning(f"Circuit breaker ended cycle: {exc}")
        except* asyncio.CancelledError:
            log.info("Runtime cancelled")
        finally:
            await self._dist_registry.stop()
            await self.sense_executor.close()
            log.info("═══ NOUS Distributed Runtime shutdown complete ═══")

    async def shutdown(self) -> None:
        self._handle_shutdown()

    async def health(self) -> dict[str, Any]:
        if self._dist_registry:
            return await self._dist_registry.health()
        return {"node": self.node_name, "status": "not_started"}
