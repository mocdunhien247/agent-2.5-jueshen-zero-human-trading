from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class CausalityAuditVerdict:
    causal_valid: bool
    max_future_leak_ms: float
    reason: str

def verify_strict_causality(
    decision_as_of_ms: float,
    feature_timestamps_ms: Sequence[float],
    max_clock_tolerance_ms: float = 0.0,
) -> CausalityAuditVerdict:
    """
    TwelveData World-Model-inspired Strict Causality Invariant (O(N) on feature vector):
    Ensures every input feature timestamp <= decision_as_of_ms + tolerance.
    Prevents look-ahead bias or future-timestamp leakage into live or replay decisions.
    """
    if not math.isfinite(decision_as_of_ms) or decision_as_of_ms <= 0.0:
        return CausalityAuditVerdict(False, 0.0, "INVALID_AS_OF_TIMESTAMP_FAIL_CLOSED")

    max_leak = 0.0
    for ts in feature_timestamps_ms:
        if not math.isfinite(ts) or ts <= 0.0:
            return CausalityAuditVerdict(False, 0.0, "CORRUPT_FEATURE_TIMESTAMP_FAIL_CLOSED")
        leak = ts - decision_as_of_ms
        if leak > max_leak:
            max_leak = leak

    if max_leak > max_clock_tolerance_ms:
        return CausalityAuditVerdict(
            False, round(max_leak, 3), f"CAUSALITY_LOOKAHEAD_VIOLATION(+{max_leak:.1f}ms)"
        )
    return CausalityAuditVerdict(True, 0.0, "CAUSALITY_INVARIANT_VERIFIED")
