from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class MacroContextVerdict:
    macro_stress_score: float   # [0.0, 1.0]
    capital_scale: float        # [0.20, 1.0]
    regime_override: Optional[str]
    reason: str

def evaluate_macro_context_shock(
    vix_level: Optional[float],
    index_logret_1: Optional[float],
    dxy_logret_1: Optional[float] = 0.0,
    tlt_logret_1: Optional[float] = 0.0,
    sector_logret_1: Optional[float] = 0.0,
) -> MacroContextVerdict:
    """
    TwelveData World-Model-inspired Cross-Asset Macro Context Guard (O(1), Fail-Closed):
    Combines VIX volatility, broad index return, USD liquidity shock (DXY), Treasury flight-to-safety (TLT),
    and sector return into a deterministic capital scaling envelope.
    """
    vals = (vix_level, index_logret_1, dxy_logret_1, tlt_logret_1, sector_logret_1)
    if any(v is None or not math.isfinite(v) for v in vals) or vix_level < 0.0:
        return MacroContextVerdict(1.0, 0.0, "S3", "CORRUPTED_MACRO_TELEMETRY_FAIL_CLOSED")

    vix_pressure = min(1.0, max(0.0, (vix_level - 18.0) / 27.0))
    index_drop_pressure = min(1.0, max(0.0, -index_logret_1 / 0.04))
    sector_drop_pressure = min(1.0, max(0.0, -sector_logret_1 / 0.05))
    fx_liquidity_pressure = min(1.0, max(0.0, dxy_logret_1 / 0.02))
    flight_to_bonds = min(1.0, max(0.0, tlt_logret_1 / 0.025))

    stress = (
        0.35 * vix_pressure
        + 0.30 * index_drop_pressure
        + 0.15 * sector_drop_pressure
        + 0.10 * fx_liquidity_pressure
        + 0.10 * flight_to_bonds
    )
    stress = round(min(1.0, max(0.0, stress)), 4)

    if stress >= 0.75 or vix_level >= 40.0 or index_logret_1 <= -0.05:
        return MacroContextVerdict(stress, 0.0, "S2", f"MACRO_SYSTEMIC_SHOCK_LOCK(stress={stress:.2f},vix={vix_level:.1f})")

    if stress >= 0.45 or vix_level >= 28.0:
        scale = max(0.25, round(1.0 - stress * 0.85, 4))
        return MacroContextVerdict(stress, scale, "S1", f"MACRO_ELEVATED_VOL_THROTTLE(stress={stress:.2f})")

    return MacroContextVerdict(stress, 1.0, None, "MACRO_CONTEXT_NOMINAL")
