from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class EvidenceBoundaryVerdict:
    approved: bool
    adjusted_sharpe: float
    reason: str

def verify_ml4t_evidence_boundary(
    raw_oos_sharpe: float,
    num_configs_tested: int,
    oos_observations: int,
    tuning_touched_holdout: bool = False,
    min_adjusted_sharpe: float = 0.80,
) -> EvidenceBoundaryVerdict:
    if tuning_touched_holdout:
        return EvidenceBoundaryVerdict(False, 0.0, 'EVIDENCE_BOUNDARY_CONTAMINATED_BLOCK')
    if not math.isfinite(raw_oos_sharpe) or num_configs_tested < 1 or oos_observations < 30:
        return EvidenceBoundaryVerdict(False, 0.0, 'INSUFFICIENT_OOS_EVIDENCE_FAIL_CLOSED')
    trials = max(1, int(num_configs_tested))
    n_obs = max(30, int(oos_observations))
    ras_penalty = math.sqrt((2.0 * math.log(trials)) / n_obs)
    adj_sharpe = raw_oos_sharpe - ras_penalty
    if adj_sharpe < min_adjusted_sharpe:
        return EvidenceBoundaryVerdict(
            False, round(adj_sharpe, 4),
            f'RADEMACHER_MULTIPLE_TESTING_REJECT(adj={adj_sharpe:.2f}<{min_adjusted_sharpe:.2f})'
        )
    return EvidenceBoundaryVerdict(True, round(adj_sharpe, 4), 'EVIDENCE_BOUNDARY_CERTIFIED')
