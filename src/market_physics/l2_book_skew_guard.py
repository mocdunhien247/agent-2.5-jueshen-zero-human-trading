from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class L2BookSkewVerdict:
    approved: bool
    l2_imbalance_ratio: float
    liquidity_retention_ratio: float
    reason: str

def evaluate_l2_orderbook_skew(
    bid_levels_size: Sequence[float],
    ask_levels_size: Sequence[float],
    prev_total_l2_depth: float,
    min_retention_ratio: float = 0.45,
    max_abs_imbalance: float = 0.85,
) -> L2BookSkewVerdict:
    if not bid_levels_size or not ask_levels_size or prev_total_l2_depth <= 0.0:
        return L2BookSkewVerdict(False, 0.0, 0.0, "EMPTY_L2_ORDERBOOK_FAIL_CLOSED")

    bid_sum = sum(bid_levels_size)
    ask_sum = sum(ask_levels_size)
    if not math.isfinite(bid_sum) or not math.isfinite(ask_sum) or bid_sum < 0.0 or ask_sum < 0.0:
        return L2BookSkewVerdict(False, 0.0, 0.0, "CORRUPT_L2_DEPTH_FAIL_CLOSED")

    total = bid_sum + ask_sum
    if total <= 1e-9:
        return L2BookSkewVerdict(False, 0.0, 0.0, "ZERO_L2_LIQUIDITY_VACUUM_BLOCK")

    retention = total / prev_total_l2_depth
    imb = (bid_sum - ask_sum) / total


    if retention < min_retention_ratio:
        return L2BookSkewVerdict(False, round(imb, 4), round(retention, 4), f"L2_LIQUIDITY_WITHDRAW_VACUUM({retention:.2f})")
    if abs(imb) > max_abs_imbalance:
        return L2BookSkewVerdict(False, round(imb, 4), round(retention, 4), f"L2_EXTREME_SKEW_SPOOFING_BLOCK({imb:.2f})")
    return L2BookSkewVerdict(True, round(imb, 4), round(retention, 4), "OK")
