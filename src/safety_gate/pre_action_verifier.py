import math
import time
from dataclasses import dataclass
from typing import List, Optional
from src.market_physics.market_spec import MarketSpec
from src.market_physics.false_breakout_detector import BreakoutSignals, evaluate_false_breakout
from src.safety_gate.shadow_council import AdversarialShadowCouncil

@dataclass
class MarketTelemetry:
    ood_score: float             # Out-of-Distribution score [0.0, 1.0]
    spoofing_ratio: float        # Cancel-to-fill anomaly ratio [0.0, 1.0]
    effective_depth_usd: float   # Bona-fide executable liquidity
    dist_to_ceiling_pct: float   # Distance to upper price limit
    dist_to_floor_pct: float     # Distance to lower price limit
    locked_capital_ratio: float  # Capital locked in T+2.5 cycle [0.0, 1.0]
    current_drawdown_pct: float  # Real-time portfolio drawdown
    order_price: Optional[float] = None
    session_phase: str = "CONTINUOUS"
    posterior_uq: Optional[float] = None  # ML4T Ch.10 Bayesian posterior uncertainty [0.0, 1.0]

@dataclass
class SafeActionEnvelope:
    allowed_actions: List[str]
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
        min_viable_order_usd: float = 0.35,
        block_periodic_auctions: bool = True,
    ):
        self.tau_ood = max(1e-6, tau_ood)
        self.tau_spoof = max(1e-6, tau_spoof)
        self.min_band_buffer_pct = max(0.0, min_band_buffer_pct)
        self.max_locked_ratio = max(0.0, max_locked_ratio)
        self.max_dd_cap_pct = max(1e-6, max_dd_cap_pct)
        self.base_position_cap_usd = max(0.0, base_position_cap_usd)
        self.min_viable_order_usd = max(0.0, min_viable_order_usd)
        self.block_periodic_auctions = block_periodic_auctions
        self.shadow_council = AdversarialShadowCouncil()

    def _is_telemetry_corrupted(self, t: MarketTelemetry) -> bool:
        fields = (
            t.ood_score, t.spoofing_ratio, t.effective_depth_usd,
            t.dist_to_ceiling_pct, t.dist_to_floor_pct,
            t.locked_capital_ratio, t.current_drawdown_pct,
        )
        if any(v is None or not math.isfinite(v) for v in fields):
            return True
        if t.ood_score < 0.0 or t.spoofing_ratio < 0.0 or t.effective_depth_usd < 0.0:
            return True
        if t.locked_capital_ratio < 0.0 or t.current_drawdown_pct < 0.0:
            return True
        if t.order_price is not None and (not math.isfinite(t.order_price) or t.order_price <= 0.0):
            return True
        if t.posterior_uq is not None and (not math.isfinite(t.posterior_uq) or t.posterior_uq < 0.0):
            return True
        return False

    def verify_and_bound(self, telemetry: MarketTelemetry, spec: MarketSpec, breakout_signals: Optional[BreakoutSignals] = None) -> SafeActionEnvelope:
        t0 = time.perf_counter()

        if self._is_telemetry_corrupted(telemetry):
            return self._defensive_envelope("CORRUPTED_TELEMETRY_FAIL_CLOSED", t0)

        if telemetry.current_drawdown_pct >= self.max_dd_cap_pct:
            return self._defensive_envelope("MAX_DD_BREACH", t0)

        if telemetry.ood_score > self.tau_ood:
            return self._defensive_envelope("OOD_REGIME_SHOCK", t0)

        if telemetry.spoofing_ratio > self.tau_spoof:
            return self._defensive_envelope("MICROSTRUCTURE_SPOOFING", t0)

        phase = (telemetry.session_phase or "CONTINUOUS").upper()
        if spec.dynamic_hose_ticks and self.block_periodic_auctions:
            if phase in ("ATO", "ATC"):
                return self._defensive_envelope(f"HOSE_PERIODIC_AUCTION_LOCK({phase})", t0)
            if phase in ("LUNCH_BREAK", "CLOSED", "PRE_OPEN"):
                return self._defensive_envelope(f"EXCHANGE_SESSION_CLOSED({phase})", t0)

        if telemetry.order_price is not None and not spec.is_valid_tick(telemetry.order_price):
            return self._defensive_envelope("INVALID_HOSE_TICK_SIZE", t0)

        if spec.has_settlement_lockup and telemetry.locked_capital_ratio > self.max_locked_ratio:
            return self._defensive_envelope("T+2.5_LIQUIDITY_LOCKUP", t0)

        if spec.has_price_bands and (
            telemetry.dist_to_ceiling_pct < self.min_band_buffer_pct
            or telemetry.dist_to_floor_pct < self.min_band_buffer_pct
        ):
            return self._defensive_envelope("PRICE_BAND_PROXIMITY", t0)

        fb_scale = 1.0
        fb_tag = "NOMINAL_VERIFIED"
        if breakout_signals is not None:
            fb_eval = evaluate_false_breakout(breakout_signals)
            if fb_eval.scale_multiplier <= 0.0:
                return self._defensive_envelope(f"FALSE_BREAKOUT_TRAP:{fb_eval.reason}", t0)
            fb_scale = fb_eval.scale_multiplier
            if fb_scale < 1.0:
                fb_tag = f"BREAKOUT_CAUTION({fb_eval.score})"

        # Bayesian Posterior UQ Shrinkage & Fractional Kelly Scaling (ML4T Ch.10)
        bayesian_scale = 1.0
        if telemetry.posterior_uq is not None:
            if telemetry.posterior_uq > 0.70:
                return self._defensive_envelope("BAYESIAN_POSTERIOR_UQ_BREACH", t0)
            bayesian_scale = max(0.20, 1.0 - (telemetry.posterior_uq ** 2))

        uncertainty_scale = max(0.10, 1.0 - (telemetry.ood_score / self.tau_ood) * 0.50)
        dd_utilization = min(1.0, telemetry.current_drawdown_pct / self.max_dd_cap_pct)
        drawdown_scale = max(0.10, 1.0 - (dd_utilization ** 2) * 0.80)

        liquidity_cap = telemetry.effective_depth_usd * 0.10
        risk_adjusted_cap = self.base_position_cap_usd * uncertainty_scale * drawdown_scale * bayesian_scale
        verdict = self.shadow_council.deliberate(telemetry, spec)
        if not verdict.approved:
            return self._defensive_envelope(f"SHADOW_VETO:{verdict.reason}", t0)
        safe_cap = min(risk_adjusted_cap, liquidity_cap) * fb_scale * verdict.consensus_scale
        if fb_tag == "NOMINAL_VERIFIED" and verdict.consensus_scale < 0.95:
            fb_tag = verdict.reason

        if safe_cap < self.min_viable_order_usd:
            return self._defensive_envelope("INSUFFICIENT_L1_LIQUIDITY", t0)

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return SafeActionEnvelope(
            allowed_actions=["BUY", "SELL", "HOLD", "REDUCE_ONLY"],
            max_position_usd=round(safe_cap, 2),
            lock_reason=fb_tag,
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
