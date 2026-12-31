from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any

from src.safety_gate.venue_rate_learner import Lane, VenueRateRegistry


@dataclass(frozen=True)
class OutboxItem:
    venue: str
    symbol: str
    lane: Lane
    idempotency_key: str
    enqueued_ts: float
    deadline_ts: float
    payload: dict[str, Any]


class VenueOutboxScheduler:
    def __init__(self, registry: VenueRateRegistry, *, max_lane_depth: int = 256) -> None:
        self.registry = registry
        self.max_lane_depth = max(1, int(max_lane_depth))
        self._risk_queue: deque[OutboxItem] = deque()
        self._entry_queue: deque[OutboxItem] = deque()
        self.dropped_counts: dict[str, int] = {}

    def _record_drop(self, reason: str) -> None:
        self.dropped_counts[reason] = self.dropped_counts.get(reason, 0) + 1

    def enqueue(self, item: OutboxItem, *, now_ts: float, position_desync: bool = False) -> tuple[bool, str]:
        ok, reason = self.registry.admit(
            venue=item.venue, lane=item.lane, idempotency_key=item.idempotency_key,
            now_ts=now_ts, deadline_ts=item.deadline_ts, position_desync=position_desync,
        )
        if not ok:
            self._record_drop(reason)
            return False, reason
        target = self._risk_queue if item.lane == "RISK_REDUCING" else self._entry_queue
        if len(target) >= self.max_lane_depth:
            if item.lane == "ENTRY":
                target.popleft()
                self._record_drop("EVICT_OLDEST_ENTRY")
            else:
                self._record_drop("RISK_QUEUE_FULL_FAIL_CLOSED")
                return False, "RISK_QUEUE_FULL_FAIL_CLOSED"
        target.append(item)
        return True, "QUEUED_PAPER_ONLY"

    def pop_next(self, *, now_ts: float) -> OutboxItem | None:
        while self._risk_queue:
            item = self._risk_queue.popleft()
            if now_ts <= item.deadline_ts:
                return item
            self._record_drop("DROP_EXPIRED_RISK_ITEM")
        while self._entry_queue:
            item = self._entry_queue.popleft()
            st = self.registry.state_for(item.venue)
            if now_ts > item.deadline_ts:
                self._record_drop("DROP_EXPIRED_ENTRY_ITEM")
                continue
            if now_ts < st.circuit_open_until_ts:
                self._entry_queue.appendleft(item)
                return None
            return item
        return None
