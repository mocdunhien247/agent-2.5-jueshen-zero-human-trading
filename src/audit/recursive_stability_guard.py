from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class RecursiveStabilityVerdict:
    stable: bool
    signal_divergence: float
    reason: str

def verify_recursive_indicator_stability(
    full_history_signal: float,
    trimmed_warmup_signal: float,
    max_allowed_divergence: float = 0.05,
) -> RecursiveStabilityVerdict:
    if not all(math.isfinite(x) for x in (full_history_signal, trimmed_warmup_signal, max_allowed_divergence)):
        return RecursiveStabilityVerdict(False, 0.0, 'CORRUPT_RECURSIVE_SIGNAL_FAIL_CLOSED')
    diff = abs(full_history_signal - trimmed_warmup_signal)
    if diff > max_allowed_divergence:
        return RecursiveStabilityVerdict(
            False, round(diff, 6),
            f'RECURSIVE_WARMUP_INSTABILITY_BLOCK(diff={diff:.4f}>{max_allowed_divergence:.4f})'
        )
    return RecursiveStabilityVerdict(True, round(diff, 6), 'RECURSIVE_STABILITY_VERIFIED')
