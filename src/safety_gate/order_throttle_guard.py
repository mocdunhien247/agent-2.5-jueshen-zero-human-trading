from __future__ import annotations

from typing import Literal
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class ThrottleCheckResult:
    allowed: bool
    orders_last_1s: int
    orders_last_60s: int
    reason: str

class ExchangeOrderThrottleGuard:
    '''Chốt chặn chống spam lệnh tần suất cao (HFT) bảo vệ hạ tầng sàn giao dịch theo quy định UBCKNN.'''
    def __init__(self, max_orders_per_sec: int = 2, max_orders_per_min: int = 20) -> None:
        self.max_per_sec = max(1, int(max_orders_per_sec))
        self.max_per_min = max(1, int(max_orders_per_min))
        self._timestamps: deque[float] = deque()

    def check_and_record(self, now_sec: float) -> ThrottleCheckResult:
        ts = float(now_sec)
        while self._timestamps and (ts - self._timestamps[0]) > 60.0:
            self._timestamps.popleft()

        cnt_60s = len(self._timestamps)
        cnt_1s = sum(1 for t in self._timestamps if (ts - t) <= 1.0)

        if cnt_1s >= self.max_per_sec:
            return ThrottleCheckResult(False, cnt_1s, cnt_60s, f'SSC_HFT_SPAM_BLOCKED_1S({cnt_1s}/{self.max_per_sec})')
        if cnt_60s >= self.max_per_min:
            return ThrottleCheckResult(False, cnt_1s, cnt_60s, f'SSC_RATE_LIMIT_BLOCKED_60S({cnt_60s}/{self.max_per_min})')

        self._timestamps.append(ts)
        return ThrottleCheckResult(True, cnt_1s + 1, cnt_60s + 1, 'ORDER_RATE_COMPLIANT')

@dataclass(frozen=True)
class ThrottleDecision:
    allowed: bool
    reason: str
    lane: Literal["RISK_REDUCING", "ENTRY"]
    affects_execution: bool = False


def evaluate_order_admission(
    *,
    lane: Literal["RISK_REDUCING", "ENTRY"],
    in_flight: int,
    max_in_flight: int,
    queue_depth: int,
    max_queue_depth: int,
    duplicate_intent: bool,
    intent_expired: bool,
    circuit_open: bool,
    position_desync: bool,
) -> ThrottleDecision:
    if position_desync and lane == "ENTRY":
        return ThrottleDecision(False, "FAIL_CLOSED_POSITION_DESYNC", lane)
    if duplicate_intent:
        return ThrottleDecision(False, "DROP_DUPLICATE_IDEMPOTENCY_KEY", lane)
    if intent_expired:
        return ThrottleDecision(False, "DROP_STALE_INTENT", lane)
    if circuit_open and lane == "ENTRY":
        return ThrottleDecision(False, "CIRCUIT_OPEN_BLOCK_ENTRY", lane)
    if in_flight >= max_in_flight and lane == "ENTRY":
        return ThrottleDecision(False, "IN_FLIGHT_CAP_EXCEEDED", lane)
    if queue_depth >= max_queue_depth and lane == "ENTRY":
        return ThrottleDecision(False, "BOUNDED_QUEUE_FULL", lane)
    return ThrottleDecision(True, "ADMITTED_PAPER_ONLY", lane)
