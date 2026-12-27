from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class ConformalSizingVerdict:
    approved: bool
    interval_width: float
    position_scale: float
    reason: str

def compute_conformal_position_scale(
    point_forecast_ret: float,
    conformal_quantile_radius: float,
    max_downside_floor: float = -0.015,
    max_interval_width: float = 0.06,
) -> ConformalSizingVerdict:
    vals = (point_forecast_ret, conformal_quantile_radius, max_downside_floor, max_interval_width)
    if any(not math.isfinite(x) for x in vals) or conformal_quantile_radius < 0.0:
        return ConformalSizingVerdict(False, 0.0, 0.0, 'CORRUPT_CONFORMAL_INTERVAL_FAIL_CLOSED')
    lower_bound = point_forecast_ret - conformal_quantile_radius
    width = 2.0 * conformal_quantile_radius
    if lower_bound < max_downside_floor:
        return ConformalSizingVerdict(
            False, round(width, 4), 0.0,
            f'CONFORMAL_LOWER_BOUND_BREACH(low={lower_bound:.4f}<{max_downside_floor:.4f})'
        )
    if width > max_interval_width:
        return ConformalSizingVerdict(
            False, round(width, 4), 0.0,
            f'CONFORMAL_UNCERTAINTY_TOO_WIDE(width={width:.4f})'
        )
    scale = max(0.25, min(1.0, round(1.0 - (width / max(1e-6, max_interval_width)) * 0.65, 4)))
    return ConformalSizingVerdict(True, round(width, 4), scale, 'CONFORMAL_POSITION_CERTIFIED')
