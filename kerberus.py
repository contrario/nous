"""
NOUS Generated Code — KerberusSecurity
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

log = logging.getLogger('nous.runtime')

# ═══ World Laws ═══

WORLD_NAME = "KerberusSecurity"
HEARTBEAT_SECONDS = 3600
COST_CEILING = 0.5
LAW_COSTCEILING = 0.5
LAW_PASSIVEONLY = True
LAW_REQUIREAUTHORIZATION = True

ENTRYPOINT_SOULS = ['Recon']
LISTENER_SOULS = ['Analyst']

# ═══ Message Types ═══

class ScanFindings(BaseModel):
    risk_score: float
    findings: str
    cve_ids: str
    source: str

class SecurityReport(BaseModel):
    executive_summary: str
    risk_score: float
    nis2_status: str
    source: str


# ═══ Soul Definitions ═══

class Soul_Recon:
    """Soul: Recon | Wake: HEARTBEAT"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Recon"
        self._runtime = runtime
        self._mood = None
        self.model = "claude-sonnet-4-6"
        self.tier = "Tier0A"
        self.senses = ['httpx_probe', 'ssl_analyze', 'shodan_internetdb', 'email_security_check', 'secret_scanner', 'virustotal_lookup']
        self.cycle_count = 0
        self.last_target = ""
        self.scans_run = 0
        self.dna_temperature = 0.1

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Recon"""
        http_data = await self._sense("httpx_probe", )
        await self._sense("ssl_analyze", )
        await self._sense("email_security_check", )
        await self._sense("shodan_internetdb", )
        self.scans_run += 1
        await self._runtime.channels.send("Recon_ScanFindings", ScanFindings(risk_score=0.0, findings=http_data, cve_ids="", source=self.name))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if isinstance(error, TimeoutError) or error_type == "timeout" or "timeout" in str(error).lower():
            _recovered = None
            for _retry in range(2):
                await asyncio.sleep(2 ** _retry)
                try:
                    await self.instinct()
                    _recovered = True
                    break
                except Exception:
                    continue
            return _recovered
        elif error_type == "error" or "error" in str(error).lower():
            await asyncio.sleep(1)
            return True
        log.warning(f'{self.name}: unhandled error: {error}')
        return False

class Soul_Analyst:
    """Soul: Analyst | Wake: LISTENER"""

    def __init__(self, runtime: NousRuntime) -> None:
        self.name = "Analyst"
        self._runtime = runtime
        self._mood = None
        self.model = "claude-haiku-4-5"
        self.tier = "Tier0A"
        self.senses = ['nvd_cve_lookup']
        self.cycle_count = 0
        self.reports_generated = 0

    async def _sense(self, tool_name: str, **kwargs: Any) -> Any:
        return await self._runtime.sense_executor.call(tool_name, kwargs)

    async def instinct(self) -> None:
        """Instinct cycle for Analyst"""
        findings = await self._runtime.channels.receive("Recon_ScanFindings")
        await self._deliver(findings)

    async def _deliver(self, findings: Any) -> None:
        """Continue with the parcel already removed from the wake channel."""
        await self._sense("nvd_cve_lookup", _pos_0=findings.cve_ids)
        self.reports_generated += 1
        await self._runtime.channels.send("Analyst_SecurityReport", SecurityReport(executive_summary="", risk_score=findings.risk_score, nis2_status="pending", source=self.name))

    async def heal(self, error: Exception) -> bool | None:
        error_type = type(error).__name__.lower()
        if isinstance(error, TimeoutError) or error_type == "timeout" or "timeout" in str(error).lower():
            _recovered = None
            for _retry in range(1):
                await asyncio.sleep(2 ** _retry)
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
    """Build event-driven runtime for KerberusSecurity"""
    rt = NousRuntime(
        world_name="KerberusSecurity",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        cost_ceiling=COST_CEILING,
    )
    rt._message_contracts = (('ScanFindings', (('risk_score', 'float', None), ('findings', 'string', None), ('cve_ids', 'string', None), ('source', 'SoulRef', None))), ('SecurityReport', (('executive_summary', 'string', None), ('risk_score', 'float', None), ('nis2_status', 'string', None), ('source', 'SoulRef', None))))

    _soul_recon = Soul_Recon(rt)
    rt.add_soul(SoulRunner(
        name="Recon",
        wake_strategy=SoulWakeStrategy.HEARTBEAT,
        instinct_fn=_soul_recon.instinct,
        heal_fn=_soul_recon.heal,
        listen_channel=None,
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0A",
        model="claude-sonnet-4-6",
    ))

    _soul_analyst = Soul_Analyst(rt)
    rt.add_soul(SoulRunner(
        name="Analyst",
        wake_strategy=SoulWakeStrategy.LISTENER,
        instinct_fn=_soul_analyst.instinct,
        delivery_fn=_soul_analyst._deliver,
        heal_fn=_soul_analyst.heal,
        listen_channel="Recon_ScanFindings",
        heartbeat_seconds=HEARTBEAT_SECONDS,
        tier="Tier0A",
        model="claude-haiku-4-5",
    ))

    return rt


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        datefmt='%H:%M:%S',
    )
    rt = build_runtime()
    asyncio.run(rt.run())