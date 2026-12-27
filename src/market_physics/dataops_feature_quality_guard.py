from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class DataOpsQualityVerdict:
    healthy: bool
    reason: str

def verify_dataops_feature_readiness(
    bars_available: int,
    required_warmup_bars: int,
    missing_bar_gaps: int,
    indicators: Mapping[str, float],
) -> DataOpsQualityVerdict:
    if bars_available < required_warmup_bars:
        return DataOpsQualityVerdict(False, f'INSUFFICIENT_INDICATOR_WARMUP({bars_available}<{required_warmup_bars})')
    if missing_bar_gaps > 0:
        return DataOpsQualityVerdict(False, f'DATAOPS_MISSING_BAR_GAPS_BLOCK({missing_bar_gaps})')
    if not indicators:
        return DataOpsQualityVerdict(False, 'EMPTY_INDICATOR_VECTOR_FAIL_CLOSED')
    for name, val in indicators.items():
        if not math.isfinite(float(val)):
            return DataOpsQualityVerdict(False, f'NON_FINITE_INDICATOR_BLOCK({name})')
    return DataOpsQualityVerdict(True, 'DATAOPS_FEATURES_HEALTHY')
