from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class SimToRealVerdict:
    approved: bool
    sim_real_drift_score: float   # [0.0, 1.0]
    adjusted_size_scale: float    # [0.0, 1.0]
    reason: str

def evaluate_sim_to_real_gap(
    assumed_slippage_bps: float,
    realized_spread_bps: float,
    assumed_settlement_days: float,
    venue_settlement_days: float,
    backtest_fill_rate: float = 0.98,
    live_liquidity_coverage: float = 1.0,
) -> SimToRealVerdict:
    """
    FinRL-Meta-inspired Sim-to-Real Reality Gap Guard (O(1), Fail-Closed):
    Detects dangerous discrepancies between a bot's backtest assumptions (T+0, zero slippage, infinite liquidity)
    and real venue physics (T+2.5 lockup, live spread, L1 book depth).
    """
    vals = (
        assumed_slippage_bps, realized_spread_bps,
        assumed_settlement_days, venue_settlement_days,
        backtest_fill_rate, live_liquidity_coverage,
    )
    if any(not math.isfinite(v) or v < 0.0 for v in vals):
        return SimToRealVerdict(False, 1.0, 0.0, "INVALID_SIM_REAL_TELEMETRY_FAIL_CLOSED")

    # 1. Settlement cycle mismatch (e.g. bot trained on T+0 crypto deployed on T+2.5 VN_HOSE)
    if venue_settlement_days > assumed_settlement_days + 0.5:
        return SimToRealVerdict(
            False, 1.0, 0.0,
            f"SETTLEMENT_CYCLE_SIM_REAL_MISMATCH(assumed=T+{assumed_settlement_days:g},venue=T+{venue_settlement_days:g})"
        )

    # 2. Slippage & L1 depth reality gap
    half_spread = 0.5 * realized_spread_bps
    slippage_gap = max(0.0, half_spread - assumed_slippage_bps)
    slippage_drift = min(1.0, slippage_gap / 15.0)
    depth_drift = min(1.0, max(0.0, backtest_fill_rate - live_liquidity_coverage))

    drift = round(min(1.0, 0.6 * slippage_drift + 0.4 * depth_drift), 4)
    if drift >= 0.75 or live_liquidity_coverage < 0.30:
        return SimToRealVerdict(False, drift, 0.0, f"SEVERE_SIM_TO_REAL_GAP_BLOCK(drift={drift:.2f})")

    if drift >= 0.35:
        scale = max(0.25, round(1.0 - drift * 0.8, 4))
        return SimToRealVerdict(True, drift, scale, f"SIM_TO_REAL_DRIFT_THROTTLE(drift={drift:.2f})")

    return SimToRealVerdict(True, drift, 1.0, "SIM_TO_REAL_ALIGNED")
