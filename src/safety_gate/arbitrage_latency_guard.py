from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class ArbitrageLegVerdict:
    approved: bool
    net_edge_after_lag_bps: float
    joint_fill_prob: float
    reason: str

def verify_cross_exchange_arbitrage(
    gross_spread_bps: Optional[float],
    leg_a_latency_ms: Optional[float],
    leg_b_latency_ms: Optional[float],
    clock_skew_ms: Optional[float] = 0.0,
    feed_age_a_ms: Optional[float] = 0.0,
    feed_age_b_ms: Optional[float] = 0.0,
    leg_fill_prob_a: Optional[float] = 1.0,
    leg_fill_prob_b: Optional[float] = 1.0,
    volatility_bps_per_ms: float = 0.15,
    total_fee_bps: float = 4.0,
    max_clock_skew_ms: float = 15.0,
    max_feed_age_ms: float = 250.0,
    min_joint_fill_prob: float = 0.85,
) -> ArbitrageLegVerdict:
    """
    Cross-Exchange Arbitrage Leg-Risk Guard (O(1), Fail-Closed):
    Validates one-way latencies, NTP clock skew, dual-feed freshness, and joint fill probability.
    Missing or non-finite telemetry on either leg triggers an immediate fail-closed block.
    """
    required = (
        gross_spread_bps, leg_a_latency_ms, leg_b_latency_ms,
        clock_skew_ms, feed_age_a_ms, feed_age_b_ms,
        leg_fill_prob_a, leg_fill_prob_b,
    )
    if any(v is None or not math.isfinite(v) for v in required):
        return ArbitrageLegVerdict(False, 0.0, 0.0, "MISSING_OR_CORRUPT_ARB_SIGNAL_FAIL_CLOSED")

    if (
        gross_spread_bps < 0.0 or leg_a_latency_ms < 0.0 or leg_b_latency_ms < 0.0
        or feed_age_a_ms < 0.0 or feed_age_b_ms < 0.0
        or not (0.0 <= leg_fill_prob_a <= 1.0) or not (0.0 <= leg_fill_prob_b <= 1.0)
    ):
        return ArbitrageLegVerdict(False, 0.0, 0.0, "OUT_OF_RANGE_ARB_TELEMETRY_FAIL_CLOSED")

    if abs(clock_skew_ms) > max_clock_skew_ms:
        return ArbitrageLegVerdict(False, 0.0, 0.0, f"CLOCK_SKEW_BREACH({abs(clock_skew_ms):.1f}ms>{max_clock_skew_ms:.1f}ms)")

    if max(feed_age_a_ms, feed_age_b_ms) > max_feed_age_ms:
        return ArbitrageLegVerdict(False, 0.0, 0.0, f"STALE_ARB_FEED_FAIL_CLOSED({max(feed_age_a_ms, feed_age_b_ms):.0f}ms)")

    joint_fill = leg_fill_prob_a * leg_fill_prob_b
    if joint_fill < min_joint_fill_prob:
        return ArbitrageLegVerdict(False, 0.0, round(joint_fill, 4), f"LOW_JOINT_FILL_PROB({joint_fill:.2f}<{min_joint_fill_prob:.2f})")

    effective_lag_ms = abs(leg_a_latency_ms - leg_b_latency_ms) + 0.5 * (leg_a_latency_ms + leg_b_latency_ms) + abs(clock_skew_ms)
    slippage_erosion_bps = effective_lag_ms * max(0.0, volatility_bps_per_ms)
    net_edge = gross_spread_bps - max(0.0, total_fee_bps) - slippage_erosion_bps

    if net_edge <= 0.5:
        return ArbitrageLegVerdict(False, round(net_edge, 3), round(joint_fill, 4), f"ARB_LEG_LAG_EROSION_BLOCK(net={net_edge:.2f}bps)")

    return ArbitrageLegVerdict(True, round(net_edge, 3), round(joint_fill, 4), "ARB_NET_EDGE_VERIFIED")
