from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class FoundationForecastVerdict:
    approved: bool
    median_expected_ret_pct: float
    path_dispersion_std_pct: float
    worst_path_ret_pct: float
    position_scale: float
    reason: str

def verify_foundation_model_paths(
    model_name: str,
    forecast_path_returns_pct: Sequence[float],
    max_allowed_dispersion_pct: float = 2.5,
    max_worst_path_loss_pct: float = 4.0,
    portfolio_beta_exposure: float = 0.0,
    max_unhedged_beta: float = 0.85,
) -> FoundationForecastVerdict:
    """
    Kronos-inspired Multi-Path Probabilistic Forecast & Beta-Neutralization Guard (O(K), Fail-Closed):
    - Audits N stochastic forecast trajectories from external Time-Series Foundation Models (Kronos/Chronos).
    - Rejects high inter-path dispersion (epistemic uncertainty), severe tail-path losses, or unhedged market beta.
    """
    if not forecast_path_returns_pct or len(forecast_path_returns_pct) < 3:
        return FoundationForecastVerdict(False, 0.0, 0.0, 0.0, 0.0, f"[{model_name}]INSUFFICIENT_FORECAST_PATHS_FAIL_CLOSED")

    clean_paths = list(forecast_path_returns_pct)
    if any(not math.isfinite(x) for x in clean_paths) or not math.isfinite(portfolio_beta_exposure):
        return FoundationForecastVerdict(False, 0.0, 0.0, 0.0, 0.0, f"[{model_name}]CORRUPT_FORECAST_VALUES_FAIL_CLOSED")

    if abs(portfolio_beta_exposure) > max_unhedged_beta:
        return FoundationForecastVerdict(
            False, 0.0, 0.0, 0.0, 0.0,
            f"[{model_name}]UNHEDGED_MARKET_BETA_EXCEEDED({portfolio_beta_exposure:.2f}>{max_unhedged_beta:.2f})"
        )

    sorted_p = sorted(clean_paths)
    n = len(sorted_p)
    median_ret = sorted_p[n // 2] if n % 2 == 1 else 0.5 * (sorted_p[n // 2 - 1] + sorted_p[n // 2])
    mean_ret = sum(sorted_p) / n
    disp_std = math.sqrt(sum((x - mean_ret) ** 2 for x in sorted_p) / n)
    worst_ret = sorted_p[0]

    if disp_std > max_allowed_dispersion_pct:
        return FoundationForecastVerdict(
            False, round(median_ret, 4), round(disp_std, 4), round(worst_ret, 4), 0.0,
            f"[{model_name}]HIGH_TRAJECTORY_DISPERSION_BLOCK(std={disp_std:.2f}%)"
        )

    if worst_ret < -abs(max_worst_path_loss_pct):
        return FoundationForecastVerdict(
            False, round(median_ret, 4), round(disp_std, 4), round(worst_ret, 4), 0.0,
            f"[{model_name}]TAIL_PATH_LOSS_BREACH({worst_ret:.2f}%)"
        )

    scale = max(0.30, round(1.0 - (disp_std / max(1e-6, max_allowed_dispersion_pct)) * 0.5, 4))
    return FoundationForecastVerdict(
        True, round(median_ret, 4), round(disp_std, 4), round(worst_ret, 4), scale,
        f"[{model_name}]FOUNDATION_PATHS_VERIFIED"
    )
