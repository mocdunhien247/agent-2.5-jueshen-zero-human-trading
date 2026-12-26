from __future__ import annotations
from collections import deque
from dataclasses import dataclass
import time
from typing import Any

@dataclass(frozen=True)
class BrokerEnvelope:
    topic: str
    channel_type: str  # 'FAST_WEBSOCKET' hoặc 'SLOW_CRAWLER'
    payload: Any
    published_at_ms: float

class InMemoryMarketMessageBroker:
    '''Cầu nối Message Broker nội bộ đồng bộ luồng WebSocket tức thời và Web Crawler vĩ mô.'''
    def __init__(self, max_queue_per_topic: int = 256) -> None:
        self.max_queue = max(8, int(max_queue_per_topic))
        self._topics: dict[str, deque[BrokerEnvelope]] = {}

    def publish(self, topic: str, payload: Any, channel_type: str = 'FAST_WEBSOCKET', now_ms: float | None = None) -> BrokerEnvelope:
        t_key = topic.strip().upper()
        if t_key not in self._topics:
            self._topics[t_key] = deque(maxlen=self.max_queue)
        ts = float(now_ms) if now_ms is not None else time.time() * 1000.0
        env = BrokerEnvelope(topic=t_key, channel_type=channel_type, payload=payload, published_at_ms=ts)
        self._topics[t_key].append(env)
        return env

    def consume_latest(self, topic: str, max_age_ms: float = 2000.0, now_ms: float | None = None) -> BrokerEnvelope | None:
        t_key = topic.strip().upper()
        q = self._topics.get(t_key)
        if not q:
            return None
        latest = q[-1]
        cur = float(now_ms) if now_ms is not None else time.time() * 1000.0
        if (cur - latest.published_at_ms) > max_age_ms:
            return None  # Fail-closed nếu thông điệp đã quá hạn
        return latest
