from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class BuyingPowerVerdict:
    approved: bool
    remaining_buying_power: float
    free_margin_ratio_pct: float
    reason: str

def evaluate_lean_buying_power_and_margin(
    total_equity: float,
    used_initial_margin: float,
    order_required_margin: float,
    estimated_fee_slippage: float = 0.0,
    min_free_margin_buffer_pct: float = 15.0,
) -> BuyingPowerVerdict:
    vals = (total_equity, used_initial_margin, order_required_margin, estimated_fee_slippage, min_free_margin_buffer_pct)
    if any(not math.isfinite(x) for x in vals) or total_equity <= 0.0 or used_initial_margin < 0.0 or order_required_margin <= 0.0:
        return BuyingPowerVerdict(False, 0.0, 0.0, 'INVALID_MARGIN_STATE_FAIL_CLOSED')
    projected_used = used_initial_margin + order_required_margin + max(0.0, estimated_fee_slippage)
    remaining = total_equity - projected_used
    free_pct = (remaining / total_equity) * 100.0
    if remaining <= 0.0:
        return BuyingPowerVerdict(False, round(remaining, 2), round(free_pct, 2), 'INSUFFICIENT_BUYING_POWER_BLOCK')
    if free_pct < min_free_margin_buffer_pct:
        return BuyingPowerVerdict(
            False, round(remaining, 2), round(free_pct, 2),
            f'MARGIN_BUFFER_BREACH({free_pct:.1f}%<{min_free_margin_buffer_pct:.1f}%)'
        )
    return BuyingPowerVerdict(True, round(remaining, 2), round(free_pct, 2), 'BUYING_POWER_VERIFIED')
