"""
NOUS Generated Code — Observatory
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
from telemetry_engine import TelemetryEngine, TelemetryConfig

log = logging.getLogger('nous.runtime')

# ═══ World Laws ═══

WORLD_NAME = "Observatory"
HEARTBEAT_SECONDS = 30
COST_CEILING = 0.5
LAW_COST_CEILING = 0.5

ENTRYPOINT_SOULS = ['Scanner']
LISTENER_SOULS = ['Analyzer', 'Reporter']

# ═══ Message Types ═══

class ScanResult(BaseModel):
    url: str
    status: int

class Report(BaseModel):
    summary: str


# ═══ Soul Definitions ═══

class Soul_Scanner:
    """Soul: Scanner | Wake: HEARTBEAT"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Scanner"
        self._runtime = runtime
        self._mood = None
        self.model = "deepseek-v4-flash"
        self.tier = "Tier0A"
        self.senses = ['http_get']
        self.cycle_count = 0
        self.scan_count = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Scanner"""
        self.scan_count += 1
        await self._sense("http_get", url="https://api.github.com/zen")
        await self._runtime.channels.send("Scanner_ScanResult", ScanResult(url="test", status=200))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if error_type == "error" or "error" in str(error).lower():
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

    def _mitosis_check(self, _metrics=None) -> bool:
        metrics = {
            "cycle_count": self.cycle_count,
            "queue_depth": getattr(self, "_queue_depth", 0),
            "latency": getattr(self, "_last_latency", 0.0),
            "error_count": getattr(self, "_error_count", 0),
            "scan_count": self.scan_count,
        }
        return (metrics.get("scan_count", 0) > 100)

    def _retire_check(self, _metrics=None) -> bool:
        metrics = {
            "cycle_count": self.cycle_count,
            "queue_depth": getattr(self, "_queue_depth", 0),
            "latency": getattr(self, "_last_latency", 0.0),
            "error_count": getattr(self, "_error_count", 0),
            "scan_count": self.scan_count,
        }
        return (metrics.get("queue_depth", 0) < 2)

    @classmethod
    def clone_factory(cls, clone_name: str, clone_tier: str | None, runtime: NousRuntime) -> 'Soul_Scanner':
        clone = cls(runtime)
        clone.name = clone_name
        clone.tier = clone_tier or "Tier0A"
        return clone

class Soul_Analyzer:
    """Soul: Analyzer | Wake: LISTENER"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Analyzer"
        self._runtime = runtime
        self._mood = None
        self.model = "deepseek-v4-flash"
        self.tier = "Tier0B"
        self.senses = []
        self.cycle_count = 0
        self.count = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Analyzer"""
        self.count += 1
        await self._runtime.channels.send("Analyzer_Report", Report(summary="analyzed"))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if error_type == "error" or "error" in str(error).lower():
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

class Soul_Reporter:
    """Soul: Reporter | Wake: LISTENER"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Reporter"
        self._runtime = runtime
        self._mood = None
        self.model = "deepseek-v4-flash"
        self.tier = "Tier0B"
        self.senses = []
        self.cycle_count = 0
        self.reports = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Reporter"""
        self.reports += 1

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if error_type == "error" or "error" in str(error).lower():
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
    """Build event-driven runtime for Observatory"""
    rt = NousRuntime(
        world_name="Observatory",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        cost_ceiling=COST_CEILING,
    )
    rt._message_contracts = (('Report', (('summary', 'str', None),)), ('ScanResult', (('url', 'str', None), ('status', 'int', None))))

    # ═══ Telemetry Engine ═══
    _telemetry = TelemetryEngine(TelemetryConfig(
        enabled=True,
        exporter="jsonl",
        endpoint=None,
        sample_rate=1.0,
        trace_senses=True,
        trace_llm=True,
        buffer_size=500,
    ))
    rt._telemetry_engine = _telemetry

    _soul_scanner = Soul_Scanner(rt)
    rt.add_soul(SoulRunner(
        name="Scanner",
        wake_strategy=SoulWakeStrategy.HEARTBEAT,
        instinct_fn=_soul_scanner.instinct,
        heal_fn=_soul_scanner.heal,
        listen_channel=None,
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0A",
        model="deepseek-v4-flash",
    ))

    _soul_analyzer = Soul_Analyzer(rt)
    rt.add_soul(SoulRunner(
        name="Analyzer",
        wake_strategy=SoulWakeStrategy.LISTENER,
        instinct_fn=_soul_analyzer.instinct,
        heal_fn=_soul_analyzer.heal,
        listen_channel="Scanner_ScanResult",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0B",
        model="deepseek-v4-flash",
    ))

    _soul_reporter = Soul_Reporter(rt)
    rt.add_soul(SoulRunner(
        name="Reporter",
        wake_strategy=SoulWakeStrategy.LISTENER,
        instinct_fn=_soul_reporter.instinct,
        heal_fn=_soul_reporter.heal,
        listen_channel="Analyzer_Report",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0B",
        model="deepseek-v4-flash",
    ))


    # ═══ Mitosis Engine ═══
    mitosis = MitosisEngine(rt, check_interval=HEARTBEAT_SECONDS / 3)
    mitosis.register(
        "Scanner",
        MitosisConfig(
            trigger_fn=_soul_scanner._mitosis_check,
            trigger_expr="",
            max_clones=2,
            cooldown_seconds=60,
            clone_tier=None,
            verify=True,
        ),
        clone_factory=lambda name, tier, parent=_soul_scanner: Soul_Scanner.clone_factory(name, tier, parent._runtime),
        listen_channel=None,
    )
    mitosis._configs["Scanner"].retire_trigger_fn = _soul_scanner._retire_check
    mitosis._configs["Scanner"].retire_cooldown_seconds = 120
    mitosis._configs["Scanner"].min_clones = 0
    rt._mitosis_engine = mitosis


    # ═══ Immune Engine ═══
    immune = ImmuneEngine(rt)
    immune.register(
        "Scanner",
        ImmuneConfig(
            adaptive_recovery=True,
            share_with_clones=True,
            antibody_lifespan_seconds=3600,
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