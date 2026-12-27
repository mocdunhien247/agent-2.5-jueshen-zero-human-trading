from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class RecoveryRiskBudget:
    drawdown_pct: float
    required_recovery_gain_pct: float
    dynamic_stop_pct: float
    capital_throttle_scale: float

def compute_drawdown_recovery_budget(
    current_drawdown_pct: float,
    realized_vol_pct: float,
    max_hard_dd_pct: float = 0.05,
) -> RecoveryRiskBudget:
    """
    QuantConnect-inspired Volatility & Drawdown-Recovery Dynamic Stoploss (O(1)).
    Accounts for asymmetric recovery math: recovery_gain = dd / (1 - dd).
    """
    if not all(math.isfinite(v) for v in (current_drawdown_pct, realized_vol_pct, max_hard_dd_pct)):
        return RecoveryRiskBudget(1.0, 999.0, 0.0, 0.0)
    dd = max(0.0, min(0.99, current_drawdown_pct))
    if dd >= max_hard_dd_pct:
        return RecoveryRiskBudget(round(dd, 4), round(dd / (1.0 - dd), 4), 0.0, 0.0)

    req_gain = dd / max(1e-6, 1.0 - dd)
    remaining_dd_room = max(0.0, max_hard_dd_pct - dd)
    vol_floor = max(0.002, realized_vol_pct * 2.0)
    dyn_stop = min(remaining_dd_room, vol_floor)
    throttle = max(0.15, (remaining_dd_room / max(1e-6, max_hard_dd_pct)) ** 1.5)
    return RecoveryRiskBudget(
        drawdown_pct=round(dd, 4),
        required_recovery_gain_pct=round(req_gain, 4),
        dynamic_stop_pct=round(dyn_stop, 4),
        capital_throttle_scale=round(throttle, 4),
    )
