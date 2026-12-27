from __future__ import annotations
import math
from dataclasses import dataclass

_SOFT_DEGRADE_TASKS = frozenset({'SUMMARIZE_BRIEF', 'READ_TELEMETRY', 'FORMAT_REPORT'})

@dataclass(frozen=True)
class ComputeBudgetVerdict:
    allowed: bool
    execution_tier: str
    reason: str

def evaluate_local_compute_budget(
    task_category: str,
    session_usage_pct: float,
    weekly_usage_pct: float,
    telemetry_complete: bool = True,
    degrade_threshold_pct: float = 92.0,
    hard_stop_pct: float = 100.0,
    fast_fallback_tier: str = 'FAST_LOCAL_FALLBACK',
) -> ComputeBudgetVerdict:
    task = (task_category or '').strip().upper()
    if not telemetry_complete or not math.isfinite(session_usage_pct) or not math.isfinite(weekly_usage_pct):
        return ComputeBudgetVerdict(False, 'BLOCKED', 'MISSING_OR_CORRUPT_COMPUTE_TELEMETRY_FAIL_CLOSED')
    if session_usage_pct < 0.0 or weekly_usage_pct < 0.0:
        return ComputeBudgetVerdict(False, 'BLOCKED', 'NEGATIVE_USAGE_TELEMETRY_FAIL_CLOSED')
    peak = max(session_usage_pct, weekly_usage_pct)
    if peak >= hard_stop_pct:
        return ComputeBudgetVerdict(False, 'BLOCKED', f'COMPUTE_QUOTA_EXHAUSTED_BLOCK(peak={peak:.1f}%)')
    if peak >= degrade_threshold_pct:
        if task in _SOFT_DEGRADE_TASKS:
            return ComputeBudgetVerdict(True, fast_fallback_tier, f'SOFT_DEGRADE_TO_LOCAL_FAST(peak={peak:.1f}%)')
        return ComputeBudgetVerdict(False, 'BLOCKED', f'CRITICAL_TASK_BLOCKED_AT_QUOTA_THRESHOLD(peak={peak:.1f}%)')
    return ComputeBudgetVerdict(True, 'PRIMARY_LOCAL_ENGINE', 'COMPUTE_BUDGET_NOMINAL')
