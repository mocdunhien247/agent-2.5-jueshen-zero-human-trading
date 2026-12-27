from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class TurbulenceVerdict:
    approved: bool
    turbulence_score: float
    regime_action: str
    reason: str

def evaluate_finrl_turbulence_index(
    asset_z_returns: Sequence[float],
    panic_threshold: float = 9.0,
    throttle_threshold: float = 4.5,
) -> TurbulenceVerdict:
    if not asset_z_returns:
        return TurbulenceVerdict(False, 0.0, 'HALT', 'EMPTY_TURBULENCE_VECTOR_FAIL_CLOSED')
    vals = list(asset_z_returns)
    if any(not math.isfinite(z) for z in vals):
        return TurbulenceVerdict(False, 0.0, 'HALT', 'CORRUPT_TURBULENCE_INPUT_FAIL_CLOSED')
    # Diagonal Mahalanobis turbulence proxy: mean squared standardized shock
    turb = sum(z * z for z in vals) / len(vals)
    if turb >= panic_threshold:
        return TurbulenceVerdict(
            False, round(turb, 4), 'LIQUIDATE_OR_HEDGE',
            f'FINRL_TURBULENCE_PANIC_LOCK(turb={turb:.2f}>={panic_threshold:.2f})'
        )
    if turb >= throttle_threshold:
        return TurbulenceVerdict(
            True, round(turb, 4), 'THROTTLE_50PCT',
            f'FINRL_TURBULENCE_ELEVATED(turb={turb:.2f})'
        )
    return TurbulenceVerdict(True, round(turb, 4), 'NOMINAL', 'TURBULENCE_NOMINAL')
