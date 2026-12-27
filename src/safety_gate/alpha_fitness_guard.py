from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class AlphaFitnessVerdict:
    approved: bool
    fitness_score: float
    execution_mode: str
    reason: str

def evaluate_worldquant_alpha_fitness(
    sharpe_ratio: float,
    daily_turnover_pct: float,
    sub_universe_sharpe: float,
    min_sharpe: float = 1.25,
    min_turnover_pct: float = 1.0,
    max_turnover_pct: float = 70.0,
    min_sub_universe_sharpe: float = 0.90,
) -> AlphaFitnessVerdict:
    vals = (sharpe_ratio, daily_turnover_pct, sub_universe_sharpe)
    if any(not math.isfinite(x) for x in vals):
        return AlphaFitnessVerdict(False, 0.0, 'PAPER_ONLY', 'CORRUPT_ALPHA_METRICS_FAIL_CLOSED')
    if sharpe_ratio < min_sharpe:
        return AlphaFitnessVerdict(False, 0.0, 'PAPER_ONLY', f'INSUFFICIENT_SHARPE({sharpe_ratio:.2f}<{min_sharpe:.2f})')
    if daily_turnover_pct < min_turnover_pct or daily_turnover_pct > max_turnover_pct:
        return AlphaFitnessVerdict(False, 0.0, 'PAPER_ONLY', f'TURNOVER_OUT_OF_BOUNDS({daily_turnover_pct:.1f}%)')
    if sub_universe_sharpe < min_sub_universe_sharpe:
        return AlphaFitnessVerdict(False, 0.0, 'PAPER_ONLY', f'SUB_UNIVERSE_FRAGILITY_BLOCK({sub_universe_sharpe:.2f})')
    fitness = round(sharpe_ratio * math.sqrt(max(0.01, (100.0 - daily_turnover_pct) / 100.0)), 4)
    return AlphaFitnessVerdict(True, fitness, 'PAPER_ONLY', 'WORLDQUANT_ALPHA_FITNESS_CERTIFIED')
