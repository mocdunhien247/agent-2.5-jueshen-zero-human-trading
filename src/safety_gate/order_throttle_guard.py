from __future__ import annotations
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
