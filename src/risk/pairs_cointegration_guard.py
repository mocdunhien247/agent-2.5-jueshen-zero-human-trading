from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class PairsGuardVerdict:
    approved: bool
    spread_z_score: float
    reason: str

def verify_chronological_label_boundary(
    train_end_idx: int,
    forecast_horizon_bars: int,
    test_start_idx: int,
    embargo_bars: int = 0,
) -> bool:
    return (train_end_idx + forecast_horizon_bars + embargo_bars) < test_start_idx

def evaluate_pairs_cointegration_safety(
    spread_z_score: float,
    cointegration_pvalue: float,
    rolling_correlation: float,
    max_z_stop: float = 3.5,
    max_pvalue: float = 0.05,
    min_corr: float = 0.65,
) -> PairsGuardVerdict:
    vals = (spread_z_score, cointegration_pvalue, rolling_correlation)
    if any(not math.isfinite(x) for x in vals):
        return PairsGuardVerdict(False, 0.0, 'CORRUPT_PAIRS_STATS_FAIL_CLOSED')
    if cointegration_pvalue > max_pvalue:
        return PairsGuardVerdict(False, round(spread_z_score, 4), f'COINTEGRATION_BROKEN(p={cointegration_pvalue:.3f})')
    if rolling_correlation < min_corr:
        return PairsGuardVerdict(False, round(spread_z_score, 4), f'PAIR_CORRELATION_DECAY({rolling_correlation:.2f})')
    if abs(spread_z_score) > max_z_stop:
        return PairsGuardVerdict(False, round(spread_z_score, 4), f'SPREAD_DIVERGENCE_STOP_LOSS(z={spread_z_score:.2f})')
    return PairsGuardVerdict(True, round(spread_z_score, 4), 'PAIRS_COINTEGRATION_VERIFIED')
