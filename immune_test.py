"""
NOUS Generated Code — Laboratory
Auto-generated from .nous source. Do not edit manually.
Runtime: Python 3.11+ asyncio | Event-Driven Architecture
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

try:
    from pydantic import BaseModel, Field
except ImportError:
    BaseModel = object
    def Field(**kw): return kw.get('default')

from runtime import NousRuntime, SoulRunner, SoulWakeStrategy
from mitosis_engine import MitosisEngine, MitosisConfig
from immune_engine import ImmuneEngine, ImmuneConfig

log = logging.getLogger('nous.runtime')

# ═══ World Laws ═══

WORLD_NAME = "Laboratory"
HEARTBEAT_SECONDS = 10
COST_CEILING = 0.5
LAW_COST_CEILING = 0.5

ENTRYPOINT_SOULS = ['Collector']
LISTENER_SOULS = ['Processor', 'Reporter']

# ═══ Message Types ═══

class DataPacket(BaseModel):
    source: str
    payload: str
    confidence: float = 0.0

class ProcessedResult(BaseModel):
    status: str
    output: str


# ═══ Soul Definitions ═══

class Soul_Collector:
    """Soul: Collector | Wake: HEARTBEAT"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Collector"
        self._runtime = runtime
        self._mood = None
        self.model = "claude-sonnet-4-6"
        self.tier = "Tier0A"
        self.senses = ['http_get']
        self.cycle_count = 0
        self.collected = 0
        self.errors = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Collector"""
        raw = await self._sense("http_get", url="https://api.example.com/feed")
        self.collected += 1
        await self._runtime.channels.send("Collector_DataPacket", DataPacket(source="collector", payload=raw, confidence=0.85))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if isinstance(error, TimeoutError) or error_type == "timeout" or "timeout" in str(error).lower():
            _recovered = None
            for _retry in range(3):
                await asyncio.sleep(2 ** _retry)
                try:
                    await self.instinct()
                    _recovered = True
                    break
                except Exception:
                    continue
            return _recovered
        elif error_type == "api_error" or "api_error" in str(error).lower():
            _recovered = None
            for _retry in range(2):
                await asyncio.sleep(1)
                try:
                    await self.instinct()
                    _recovered = True
                    break
                except Exception:
                    continue
            log.warning(f'{self.name}: ALERT sent to ops')
            return _recovered
        log.warning(f'{self.name}: unhandled error: {error}')
        return False

    def _mitosis_check(self, _metrics=None) -> bool:
        metrics = {
            "cycle_count": self.cycle_count,
            "queue_depth": getattr(self, "_queue_depth", 0),
            "latency": getattr(self, "_last_latency", 0.0),
            "error_count": getattr(self, "_error_count", 0),
            "collected": self.collected,
            "errors": self.errors,
        }
        return (metrics.get("queue_depth", 0) > 10)

    @classmethod
    def clone_factory(cls, clone_name: str, clone_tier: str | None, runtime: NousRuntime) -> 'Soul_Collector':
        clone = cls(runtime)
        clone.name = clone_name
        clone.tier = clone_tier or "Tier0A"
        return clone

class Soul_Processor:
    """Soul: Processor | Wake: LISTENER"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Processor"
        self._runtime = runtime
        self._mood = None
        self.model = "deepseek-flash"
        self.tier = "Tier1"
        self.senses = ['http_post']
        self.cycle_count = 0
        self.processed = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Processor"""
        msg = await self._runtime.channels.receive("Collector_DataPacket")
        await self._deliver(msg)

    async def _deliver(self, msg: Any) -> None:
        """Continue with the parcel already removed from the wake channel."""
        self.processed += 1
        await self._runtime.channels.send("Processor_ProcessedResult", ProcessedResult(status="ok", output=msg.payload))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if isinstance(error, TimeoutError) or error_type == "timeout" or "timeout" in str(error).lower():
            _recovered = None
            for _retry in range(2):
                await asyncio.sleep(1)
                try:
                    await self.instinct()
                    _recovered = True
                    break
                except Exception:
                    continue
            return _recovered
        log.warning(f'{self.name}: unhandled error: {error}')
        return False

class Soul_Reporter:
    """Soul: Reporter | Wake: LISTENER"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Reporter"
        self._runtime = runtime
        self._mood = None
        self.model = "deepseek-flash"
        self.tier = "Tier1"
        self.senses = ['http_post']
        self.cycle_count = 0
        self.reports = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Reporter"""
        result = await self._runtime.channels.receive("Processor_ProcessedResult")
        await self._deliver(result)

    async def _deliver(self, result: Any) -> None:
        """Continue with the parcel already removed from the wake channel."""
        self.reports += 1
        await self._sense("http_post", url="https://hooks.slack.com/notify", body=result.output)

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if isinstance(error, TimeoutError) or error_type == "timeout" or "timeout" in str(error).lower():
            _recovered = None
            for _retry in range(1):
                await asyncio.sleep(1)
                try:
                    await self.instinct()
                    _recovered = True
                    break
                except Exception:
                    continue
            return _recovered
        log.warning(f'{self.name}: unhandled error: {error}')
        return False

# ═══ Runtime Builder ═══

def build_runtime() -> NousRuntime:
    """Build event-driven runtime for Laboratory"""
    rt = NousRuntime(
        world_name="Laboratory",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        cost_ceiling=COST_CEILING,
    )
    rt._message_contracts = (('DataPacket', (('source', 'string', None), ('payload', 'string', None), ('confidence', 'float', '0.0'))), ('ProcessedResult', (('status', 'string', None), ('output', 'string', None))))

    _soul_collector = Soul_Collector(rt)
    rt.add_soul(SoulRunner(
        name="Collector",
        wake_strategy=SoulWakeStrategy.HEARTBEAT,
        instinct_fn=_soul_collector.instinct,
        heal_fn=_soul_collector.heal,
        listen_channel=None,
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0A",
        model="claude-sonnet-4-6",
    ))

    _soul_processor = Soul_Processor(rt)
    rt.add_soul(SoulRunner(
        name="Processor",
        wake_strategy=SoulWakeStrategy.LISTENER,
        instinct_fn=_soul_processor.instinct,
        delivery_fn=_soul_processor._deliver,
        heal_fn=_soul_processor.heal,
        listen_channel="Collector_DataPacket",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier1",
        model="deepseek-flash",
    ))

    _soul_reporter = Soul_Reporter(rt)
    rt.add_soul(SoulRunner(
        name="Reporter",
        wake_strategy=SoulWakeStrategy.LISTENER,
        instinct_fn=_soul_reporter.instinct,
        delivery_fn=_soul_reporter._deliver,
        heal_fn=_soul_reporter.heal,
        listen_channel="Processor_ProcessedResult",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier1",
        model="deepseek-flash",
    ))


    # ═══ Mitosis Engine ═══
    mitosis = MitosisEngine(rt, check_interval=HEARTBEAT_SECONDS / 3)
    mitosis.register(
        "Collector",
        MitosisConfig(
            trigger_fn=_soul_collector._mitosis_check,
            trigger_expr="",
            max_clones=2,
            cooldown_seconds=60,
            clone_tier="Groq",
            verify=True,
        ),
        clone_factory=lambda name, tier, parent=_soul_collector: Soul_Collector.clone_factory(name, tier, parent._runtime),
        listen_channel=None,
    )
    rt._mitosis_engine = mitosis


    # ═══ Immune Engine ═══
    immune = ImmuneEngine(rt)
    immune.register(
        "Collector",
        ImmuneConfig(
            adaptive_recovery=True,
            share_with_clones=True,
            antibody_lifespan_seconds=3600,
        ),
    )
    immune.register(
        "Processor",
        ImmuneConfig(
            adaptive_recovery=True,
            share_with_clones=True,
            antibody_lifespan_seconds=1800,
        ),
    )
    rt._immune_engine = immune

    return rt


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        datefmt='%H:%M:%S',
    )
    rt = build_runtime()
    asyncio.run(rt.run())