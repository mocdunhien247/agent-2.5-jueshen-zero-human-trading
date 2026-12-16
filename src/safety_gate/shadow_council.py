from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.market_physics.market_spec import MarketSpec

if TYPE_CHECKING:
    from src.safety_gate.pre_action_verifier import MarketTelemetry


@dataclass(frozen=True)
class ShadowVerdict:
    approved: bool
    consensus_scale: float
    veto_agent: str
    reason: str
    latency_us: float


class AdversarialShadowCouncil:
    """Sub-50us 3-Agent Adversarial Red-Team Council validating market physics before order routing."""

    def __init__(self, min_consensus_scale: float = 0.25):
        self.min_consensus_scale = max(0.05, min_consensus_scale)

    def deliberate(self, telemetry: MarketTelemetry, spec: MarketSpec) -> ShadowVerdict:
        t0 = time.perf_counter()

        # Agent 1: Liquidity Predator (Spoofing x Thin-Book x Price-Band Trap)
        band_dist = min(telemetry.dist_to_ceiling_pct, telemetry.dist_to_floor_pct)
        predator_risk = telemetry.spoofing_ratio * (1.25 if spec.has_price_bands and band_dist < 0.02 else 1.0)
        if telemetry.effective_depth_usd < 15_000.0 and telemetry.spoofing_ratio > 0.35:
            return self._veto("LIQUIDITY_PREDATOR", "THIN_BOOK_SPOOF_TRAP", t0)
        if predator_risk > 0.62:
            return self._veto("LIQUIDITY_PREDATOR", "BAND_EDGE_SPOOF_AMBUSH", t0)
        predator_scale = max(0.30, 1.0 - predator_risk * 0.65)

        # Agent 2: Black-Swan Stress Agent (OOD x Drawdown x T+2.5 Lockup Contagion)
        lock_stress = telemetry.locked_capital_ratio if spec.has_settlement_lockup else 0.0
        tail_index = (telemetry.ood_score * 0.55) + (lock_stress * 0.30) + (telemetry.current_drawdown_pct * 4.0)
        if tail_index > 0.78:
            return self._veto("BLACK_SWAN_STRESS", "COMPOUND_TAIL_CONTAGION", t0)
        swan_scale = max(0.25, 1.0 - tail_index * 0.75)

        # Agent 3: Microstructure Arbiter (HOSE Tick & Session Phase Integrity)
        phase = (telemetry.session_phase or "CONTINUOUS").upper()
        if spec.dynamic_hose_ticks:
            if phase in ("ATO", "ATC", "LUNCH_BREAK", "CLOSED", "PRE_OPEN"):
                return self._veto("MICROSTRUCTURE_ARBITER", f"HOSE_PHASE_VETO({phase})", t0)
            if telemetry.order_price is not None and not spec.is_valid_tick(telemetry.order_price):
                return self._veto("MICROSTRUCTURE_ARBITER", "HOSE_TICK_VETO", t0)
        arbiter_scale = 0.85 if phase == "PLO" else 1.0

        consensus = round(min(predator_scale, swan_scale, arbiter_scale), 4)
        if consensus < self.min_consensus_scale:
            return self._veto("SHADOW_COUNCIL_QUORUM", "INSUFFICIENT_CONSENSUS_SCALE", t0)

        lat_us = round((time.perf_counter() - t0) * 1_000_000.0, 2)
        return ShadowVerdict(
            approved=True,
            consensus_scale=consensus,
            veto_agent="NONE",
            reason=f"COUNCIL_CONSENSUS({int(consensus * 100)}%)",
            latency_us=lat_us,
        )

    def _veto(self, agent_name: str, reason: str, t0: float) -> ShadowVerdict:
        lat_us = round((time.perf_counter() - t0) * 1_000_000.0, 2)
        return ShadowVerdict(
            approved=False,
            consensus_scale=0.0,
            veto_agent=agent_name,
            reason=f"{agent_name}:{reason}",
            latency_us=lat_us,
        )
