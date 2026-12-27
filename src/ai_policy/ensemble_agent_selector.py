from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class EnsembleSelectionVerdict:
    approved: bool
    selected_agent: str
    selected_sharpe: float
    reason: str

def select_finrl_ensemble_leader(
    agent_rolling_sharpes: Mapping[str, float],
    min_viable_sharpe: float = 0.15,
) -> EnsembleSelectionVerdict:
    if not agent_rolling_sharpes:
        return EnsembleSelectionVerdict(False, 'NONE', 0.0, 'NO_ENSEMBLE_AGENTS_FAIL_CLOSED')
    valid = {k: float(v) for k, v in agent_rolling_sharpes.items() if math.isfinite(float(v))}
    if not valid:
        return EnsembleSelectionVerdict(False, 'NONE', 0.0, 'CORRUPT_ENSEMBLE_SHARPES_FAIL_CLOSED')
    best_agent, best_sr = max(valid.items(), key=lambda kv: kv[1])
    if best_sr < min_viable_sharpe:
        return EnsembleSelectionVerdict(
            False, best_agent, round(best_sr, 4),
            f'ALL_ENSEMBLE_AGENTS_DEGRADED(best={best_agent}:{best_sr:.2f})'
        )
    return EnsembleSelectionVerdict(True, best_agent, round(best_sr, 4), f'ENSEMBLE_LEADER[{best_agent}]')
