from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class FuturesSizingAndHalfLife:
    inv_vol_hedge_weight: float   # [0.25, 1.25] Inverse-volatility adjusted hedge weight
    ou_half_life_bars: float      # Ornstein-Uhlenbeck mean-reversion half-life of basis
    slow_recovery_lock: bool      # True if basis recovery is too slow for T+2.5 horizon
    reason: str

def compute_inv_vol_and_half_life(
    futures_vol_pct: float,
    target_vol_pct: float = 0.012,
    ar1_phi: float = 0.85,
    max_half_life_bars: float = 20.0,
) -> FuturesSizingAndHalfLife:
    """
    QuantConnect-inspired Inverse-Volatility Futures Sizing & OU Half-Life Guard (O(1)):
    - Scales VN30F1M hedge weight inversely to realized futures volatility.
    - Computes Ornstein-Uhlenbeck half-life = -ln(2) / ln(phi) to detect slow basis recovery.
    """
    if not all(math.isfinite(x) for x in (futures_vol_pct, target_vol_pct, ar1_phi)):
        return FuturesSizingAndHalfLife(1.0, 999.0, True, "INVALID_VOL_OR_PHI_FAIL_CLOSED")

    safe_vol = max(1e-4, futures_vol_pct)
    raw_weight = target_vol_pct / safe_vol
    clamped_weight = max(0.25, min(1.25, raw_weight))

    if ar1_phi >= 0.999:
        half_life = 999.0
    elif ar1_phi <= 0.01:
        half_life = 0.1
    else:
        half_life = -math.log(2.0) / math.log(ar1_phi)

    slow_lock = half_life > max_half_life_bars
    reason = f"SLOW_BASIS_HALF_LIFE({half_life:.1f}>{max_half_life_bars:.0f})" if slow_lock else "NOMINAL_INV_VOL_AND_HALF_LIFE"
    return FuturesSizingAndHalfLife(
        inv_vol_hedge_weight=round(clamped_weight, 4),
        ou_half_life_bars=round(half_life, 2),
        slow_recovery_lock=slow_lock,
        reason=reason,
    )
