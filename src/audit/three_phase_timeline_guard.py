from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class ThreePhaseTimelineVerdict:
    valid: bool
    reason: str

def verify_training_testing_trading_timeline(
    train_end_ts: float,
    test_start_ts: float,
    test_end_ts: float,
    paper_trading_start_ts: float,
) -> ThreePhaseTimelineVerdict:
    vals = (train_end_ts, test_start_ts, test_end_ts, paper_trading_start_ts)
    if any(not math.isfinite(x) or x <= 0.0 for x in vals):
        return ThreePhaseTimelineVerdict(False, 'CORRUPT_TIMELINE_BOUNDARIES_FAIL_CLOSED')
    if not (train_end_ts < test_start_ts < test_end_ts < paper_trading_start_ts):
        return ThreePhaseTimelineVerdict(False, 'THREE_PHASE_LEAKAGE_OR_MISSING_TESTING_STAGE')
    return ThreePhaseTimelineVerdict(True, 'THREE_PHASE_TIMELINE_VERIFIED')
