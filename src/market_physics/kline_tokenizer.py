from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class HierarchicalKlineToken:
    coarse_regime_token: str    # "BULL_IMPULSE" | "BEAR_CASCADE" | "WICK_REJECTION" | "COMPRESSION"
    volatility_tier_token: str  # "LOW_VOL" | "MID_VOL" | "EXTREME_VOL"
    composite_token_id: str     # e.g. "BEAR_CASCADE::EXTREME_VOL"
    body_to_range_ratio: float
    anomaly_flag: bool

def tokenize_kline_hierarchical(
    open_ret_pct: float,
    high_ret_pct: float,
    low_ret_pct: float,
    close_ret_pct: float,
    volume_z_score: float = 0.0,
) -> HierarchicalKlineToken:
    """
    Kronos-inspired Hierarchical Discrete K-Line Tokenizer (O(1), Scale-Invariant):
    Quantizes relative OHLCV bar geometry into a 2-level discrete token for fast cross-venue lookup.
    """
    vals = (open_ret_pct, high_ret_pct, low_ret_pct, close_ret_pct, volume_z_score)
    if any(not math.isfinite(v) for v in vals) or high_ret_pct < low_ret_pct:
        return HierarchicalKlineToken("CORRUPT_BAR", "EXTREME_VOL", "CORRUPT_BAR::EXTREME_VOL", 0.0, True)

    bar_range = max(1e-6, high_ret_pct - low_ret_pct)
    body = close_ret_pct - open_ret_pct
    body_ratio = abs(body) / bar_range

    # Level 1: Coarse Candlestick Geometry Token
    if bar_range < 0.25 and abs(body) < 0.12:
        coarse = "COMPRESSION"
    elif body_ratio < 0.30 and bar_range >= 1.20:
        coarse = "WICK_REJECTION"
    elif body >= 0.0:
        coarse = "BULL_IMPULSE"
    else:
        coarse = "BEAR_CASCADE"

    # Level 2: Volatility & Volume Tier Token
    if bar_range >= 3.50 or abs(volume_z_score) >= 3.0:
        vol_tier = "EXTREME_VOL"
    elif bar_range >= 1.20 or abs(volume_z_score) >= 1.5:
        vol_tier = "MID_VOL"
    else:
        vol_tier = "LOW_VOL"

    anomaly = (vol_tier == "EXTREME_VOL") or (coarse == "WICK_REJECTION" and abs(volume_z_score) >= 2.5)
    return HierarchicalKlineToken(
        coarse_regime_token=coarse,
        volatility_tier_token=vol_tier,
        composite_token_id=f"{coarse}::{vol_tier}",
        body_to_range_ratio=round(min(1.0, body_ratio), 4),
        anomaly_flag=anomaly,
    )
