from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class ExecutionTimingDecision:
    dispatch_now: bool
    spread_multiple: float
    reason: str

def evaluate_execution_timing(
    current_spread_bps: float,
    median_spread_bps: float,
    is_risk_hedge: bool = False,
    max_spread_multiple: float = 2.5,
) -> ExecutionTimingDecision:
    """
    QuantConnect Trading Costs Optimization Gate (O(1)):
    Defers non-urgent alpha entries during transient spread spikes while bypassing for S2/S3 hedges.
    """
    if not all(math.isfinite(v) and v >= 0.0 for v in (current_spread_bps, median_spread_bps)):
        return ExecutionTimingDecision(False, 999.0, "INVALID_SPREAD_FAIL_CLOSED")
    mult = current_spread_bps / max(0.1, median_spread_bps)
    if is_risk_hedge:
        return ExecutionTimingDecision(True, round(mult, 2), "HEDGE_PRIORITY_DISPATCH")
    if mult > max_spread_multiple:
        return ExecutionTimingDecision(False, round(mult, 2), f"DEFER_SPREAD_SPIKE({mult:.2f}x>{max_spread_multiple:.2f}x)")
    return ExecutionTimingDecision(True, round(mult, 2), "OPTIMAL_SPREAD_WINDOW")
