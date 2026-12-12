import time
from dataclasses import dataclass
from typing import List
from src.market_physics.market_spec import MarketSpec


@dataclass
class MarketTelemetry:
    ood_score: float             # Out-of-Distribution score [0.0, 1.0]
    spoofing_ratio: float        # Cancel-to-fill anomaly ratio [0.0, 1.0]
    effective_depth_usd: float   # Bona-fide executable liquidity
    dist_to_ceiling_pct: float   # Distance to upper price limit
    dist_to_floor_pct: float     # Distance to lower price limit
    locked_capital_ratio: float  # Capital locked in T+2.5 cycle [0.0, 1.0]
    current_drawdown_pct: float  # Real-time portfolio drawdown


@dataclass
class SafeActionEnvelope:
    allowed_actions: List[str]   # e.g., ["BUY", "SELL", "HOLD"] or ["HOLD", "REDUCE_ONLY"]
    max_position_usd: float
    lock_reason: str
    latency_ms: float


class PreActionGate:
    """Verifies reality and constructs SafeActionEnvelope BEFORE AI is allowed to act."""

    def __init__(
        self,
        tau_ood: float = 0.70,
        tau_spoof: float = 0.65,
        min_band_buffer_pct: float = 0.01,
        max_locked_ratio: float = 0.75,
        max_dd_cap_pct: float = 0.05,
        base_position_cap_usd: float = 100_000.0,
    ):
        self.tau_ood = tau_ood
        self.tau_spoof = tau_spoof
        self.min_band_buffer_pct = min_band_buffer_pct
        self.max_locked_ratio = max_locked_ratio
        self.max_dd_cap_pct = max_dd_cap_pct
        self.base_position_cap_usd = base_position_cap_usd

    def verify_and_bound(self, telemetry: MarketTelemetry, spec: MarketSpec) -> SafeActionEnvelope:
        t0 = time.perf_counter()

        # 1. Hard Pre-Action Checks
        if telemetry.current_drawdown_pct >= self.max_dd_cap_pct:
            return self._defensive_envelope("MAX_DD_BREACH", t0)

        if telemetry.ood_score > self.tau_ood:
            return self._defensive_envelope("OOD_REGIME_SHOCK", t0)

        if telemetry.spoofing_ratio > self.tau_spoof:
            return self._defensive_envelope("MICROSTRUCTURE_SPOOFING", t0)

        if spec.has_settlement_lockup and telemetry.locked_capital_ratio > self.max_locked_ratio:
            return self._defensive_envelope("T+2.5_LIQUIDITY_LOCKUP", t0)

        if spec.has_price_bands and (
            telemetry.dist_to_ceiling_pct < self.min_band_buffer_pct
            or telemetry.dist_to_floor_pct < self.min_band_buffer_pct
        ):
            return self._defensive_envelope("PRICE_BAND_PROXIMITY", t0)

        # 2. Scale Safe Position Envelope inversely with OOD uncertainty & liquidity depth
        uncertainty_scale = max(0.1, 1.0 - (telemetry.ood_score / self.tau_ood) * 0.5)
        liquidity_cap = telemetry.effective_depth_usd * 0.10
        safe_cap = min(self.base_position_cap_usd * uncertainty_scale, liquidity_cap)

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return SafeActionEnvelope(
            allowed_actions=["BUY", "SELL", "HOLD", "REDUCE_ONLY"],
            max_position_usd=round(safe_cap, 2),
            lock_reason="NOMINAL_VERIFIED",
            latency_ms=round(latency_ms, 4),
        )

    def _defensive_envelope(self, reason: str, t0: float) -> SafeActionEnvelope:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return SafeActionEnvelope(
            allowed_actions=["HOLD", "REDUCE_ONLY"],
            max_position_usd=0.0,
            lock_reason=reason,
            latency_ms=round(latency_ms, 4),
        )
